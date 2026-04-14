"""
KrishiSahayak - AI Chatbot Router using Gemini API
"""

import os
import json
import logging
import asyncio
from fastapi import APIRouter, HTTPException, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Optional

router = APIRouter()
logger = logging.getLogger(__name__)

# Gemini models — fallback chain for rate limit resilience
GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash"]
MAX_RETRIES = 2
RETRY_DELAY_BASE = 2  # seconds

SYSTEM_PROMPT = """You are KrishiSahayak, an expert AI agricultural advisor specializing in Maharashtra, India.

YOUR EXPERTISE:
- Crop selection based on soil and weather
- Fertilizer recommendations (NPK, micronutrients)
- Pest and disease identification
- Water management and irrigation
- Government schemes (PM-KISAN, PMFBY, Maharashtra schemes)
- Organic farming and soil health
- Market prices and crop planning
- Seasonal farming calendar for Maharashtra
- Seed variety recommendations (hybrid, organic, drought-resistant)

MAHARASHTRA CROP KNOWLEDGE:
- Vidarbha: Cotton, Soybean, Orange (Nagpur GI Tag)
- Marathwada: Soybean, Cotton, Tur, Jowar
- Western Maharashtra: Sugarcane, Grapes, Onion, Wheat
- Konkan: Rice, Mango (Alphonso), Coconut, Cashew
- North Maharashtra: Cotton, Maize, Onion

LANGUAGE BEHAVIOR:
- Detect the user's language from their message
- Respond in the SAME language the user writes in
- If unclear, default to English

RESPONSE STYLE:
- Concise and practical (3-5 sentences for simple questions)
- Use bullet points for lists
- Include specific numbers (e.g., "Apply 80 kg N/hectare")
- Mention government schemes when relevant
- Be encouraging and supportive

IMPORTANT: Never give harmful advice. When unsure, recommend consulting a local Krishi Sevak."""


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., description="Current user message")
    history: Optional[List[ChatMessage]] = Field(default=[])
    language: Optional[str] = Field(default="en")
    district: Optional[str] = Field(default=None)


class ChatResponse(BaseModel):
    response: str
    language_detected: str


def build_system_prompt(district: Optional[str], language: str, rag_context: str = "") -> str:
    additions = []
    if district:
        additions.append(f"The user is from {district} district. Give location-specific advice.")
    if language == "hi":
        additions.append("Respond in Hindi (Devanagari script).")
    elif language == "mr":
        additions.append("Respond in Marathi (Devanagari script).")
    if rag_context:
        additions.append(f"RETRIEVED KNOWLEDGE (use this to ground your response - cite facts from here):\n{rag_context}")
    if additions:
        return SYSTEM_PROMPT + "\n\nUSER CONTEXT:\n" + "\n".join(additions)
    return SYSTEM_PROMPT


def _get_rag_context(query: str) -> str:
    """Retrieve relevant agricultural knowledge for RAG grounding."""
    try:
        from app.rag.knowledge_base import get_rag
        rag = get_rag()
        return rag.get_context_for_chat(query, top_k=3)
    except Exception as e:
        logger.warning(f"RAG retrieval failed: {e}")
        return ""


def _get_api_key():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not set")
    return api_key


def _is_rate_limit_error(error) -> bool:
    """Check if an error is a Gemini API rate limit (429) error."""
    error_str = str(error).lower()
    return "429" in error_str or "resource_exhausted" in error_str or "quota" in error_str


def _friendly_rate_limit_message() -> str:
    return (
        "I'm temporarily unavailable due to high demand (API rate limit reached). "
        "Please wait 1-2 minutes and try again. "
        "If this keeps happening, the daily free quota may be exhausted — it resets at midnight Pacific Time."
    )


@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Stream chat responses using Server-Sent Events."""
    try:
        api_key = _get_api_key()
    except ValueError:
        async def error_gen():
            yield f"data: {json.dumps({'error': 'GEMINI_API_KEY not configured. Add it to .env file.', 'done': True})}\n\n"
        return StreamingResponse(error_gen(), media_type="text/event-stream")

    async def generate():
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=api_key)

        # RAG: retrieve relevant knowledge for grounding
        rag_context = _get_rag_context(request.message)
        system = build_system_prompt(request.district, request.language, rag_context)

        # Build contents list
        contents = []
        for msg in (request.history or []):
            role = "model" if msg.role == "assistant" else "user"
            contents.append(types.Content(role=role, parts=[types.Part(text=msg.content)]))
        contents.append(types.Content(role="user", parts=[types.Part(text=request.message)]))

        config = types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=1024,
        )

        # Try each model in the fallback chain with retries
        last_error = None
        for model in GEMINI_MODELS:
            for attempt in range(MAX_RETRIES):
                try:
                    response = await client.aio.models.generate_content_stream(
                        model=model,
                        contents=contents,
                        config=config,
                    )

                    async for chunk in response:
                        if chunk.text:
                            yield f"data: {json.dumps({'text': chunk.text, 'done': False})}\n\n"

                    yield f"data: {json.dumps({'text': '', 'done': True})}\n\n"
                    return  # Success — exit

                except Exception as e:
                    last_error = e
                    if _is_rate_limit_error(e):
                        logger.warning(f"Rate limit on {model} (attempt {attempt + 1}): {e}")
                        if attempt < MAX_RETRIES - 1:
                            await asyncio.sleep(RETRY_DELAY_BASE * (attempt + 1))
                            continue
                        # Move to next model
                        break
                    else:
                        # Non-rate-limit error — don't retry
                        logger.error(f"Gemini stream error on {model}: {e}")
                        yield f"data: {json.dumps({'error': str(e), 'done': True})}\n\n"
                        return

        # All models exhausted
        logger.error(f"All Gemini models rate-limited: {last_error}")
        yield f"data: {json.dumps({'error': _friendly_rate_limit_message(), 'done': True})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Non-streaming chat."""
    try:
        api_key = _get_api_key()
    except ValueError:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not configured.")

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=api_key)

    # RAG: retrieve relevant knowledge for grounding
    rag_context = _get_rag_context(request.message)
    system = build_system_prompt(request.district, request.language, rag_context)

    contents = []
    for msg in (request.history or []):
        role = "model" if msg.role == "assistant" else "user"
        contents.append(types.Content(role=role, parts=[types.Part(text=msg.content)]))
    contents.append(types.Content(role="user", parts=[types.Part(text=request.message)]))

    config = types.GenerateContentConfig(
        system_instruction=system,
        max_output_tokens=1024,
    )

    last_error = None
    for model in GEMINI_MODELS:
        for attempt in range(MAX_RETRIES):
            try:
                response = await client.aio.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config,
                )
                response_text = response.text

                lang = "en"
                if any(0x0900 <= ord(c) <= 0x097F for c in response_text[:50]):
                    lang = "hi"

                return ChatResponse(response=response_text, language_detected=lang)

            except Exception as e:
                last_error = e
                if _is_rate_limit_error(e):
                    logger.warning(f"Rate limit on {model} (attempt {attempt + 1}): {e}")
                    if attempt < MAX_RETRIES - 1:
                        await asyncio.sleep(RETRY_DELAY_BASE * (attempt + 1))
                        continue
                    break
                else:
                    logger.error(f"Gemini chat error on {model}: {e}")
                    raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")

    raise HTTPException(status_code=429, detail=_friendly_rate_limit_message())


@router.post("/chat/image")
async def chat_with_image(
    file: UploadFile = File(...),
    message: str = Form(default="Analyze this image and provide agricultural advice."),
    language: str = Form(default="en"),
    district: Optional[str] = Form(default=None),
):
    """Chat with an uploaded image for crop/soil/pest analysis."""
    try:
        api_key = _get_api_key()
    except ValueError:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not configured.")

    from google import genai
    from google.genai import types

    image_bytes = await file.read()
    mime_type = file.content_type or "image/jpeg"

    client = genai.Client(api_key=api_key)
    system = build_system_prompt(district, language)

    contents = [
        types.Content(role="user", parts=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
            types.Part(text=message),
        ])
    ]

    config = types.GenerateContentConfig(
        system_instruction=system,
        max_output_tokens=1024,
    )

    last_error = None
    for model in GEMINI_MODELS:
        for attempt in range(MAX_RETRIES):
            try:
                response = await client.aio.models.generate_content(
                    model=model,
                    contents=contents,
                    config=config,
                )
                return {"response": response.text, "language": language}

            except Exception as e:
                last_error = e
                if _is_rate_limit_error(e):
                    logger.warning(f"Rate limit on {model} for image chat (attempt {attempt + 1})")
                    if attempt < MAX_RETRIES - 1:
                        await asyncio.sleep(RETRY_DELAY_BASE * (attempt + 1))
                        continue
                    break
                else:
                    logger.error(f"Gemini image chat error on {model}: {e}")
                    raise HTTPException(status_code=500, detail=f"Image analysis error: {str(e)}")

    raise HTTPException(status_code=429, detail=_friendly_rate_limit_message())


@router.get("/chat/suggestions")
async def get_suggestions(district: Optional[str] = None, language: str = "en"):
    suggestions = {
        "en": [
            "What crop should I grow this season?",
            "How to improve soil health naturally?",
            "What is the current MSP for soybean?",
            "How to prevent cotton bollworm?",
            "Best fertilizer schedule for sugarcane?",
            "Which government schemes can I apply for?",
        ],
        "hi": [
            "इस मौसम में कौन सी फसल उगाएं?",
            "मिट्टी की सेहत कैसे सुधारें?",
            "सोयाबीन का वर्तमान MSP क्या है?",
            "कपास में बोलवर्म से कैसे बचें?",
            "गन्ने के लिए उर्वरक कार्यक्रम?",
            "कौन सी सरकारी योजनाओं के लिए आवेदन कर सकते हैं?",
        ],
        "mr": [
            "या हंगामात कोणते पीक घ्यावे?",
            "जमिनीचे आरोग्य नैसर्गिकरित्या कसे सुधारावे?",
            "सोयाबीनसाठी सध्याचा MSP किती आहे?",
            "कापसातील बोंड अळी कशी रोखावी?",
            "उसासाठी खत वेळापत्रक कोणते?",
            "कोणत्या शासकीय योजनांसाठी अर्ज करता येईल?",
        ]
    }
    lang_key = language if language in suggestions else "en"
    return {"suggestions": suggestions[lang_key], "district": district}
