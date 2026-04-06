"""
KrishiSahayak - AI Chatbot Router using Gemini API
===================================================
Uses Gemini 1.5 Flash with:
- Streaming for real-time responses
- Agricultural system prompt
- Multilingual support (English, Hindi, Marathi)
- Conversation history
"""

import os
import json
import logging
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import List, Optional
from google import genai
from google.genai import types

router = APIRouter()
logger = logging.getLogger(__name__)

GEMINI_MODEL = "gemini-1.5-flash"

# ── Agricultural System Prompt ───────────────────────────────────
SYSTEM_PROMPT = """You are KrishiSahayak (कृषी सहायक / कृषि सहायक), an expert AI agricultural advisor
specializing in Maharashtra, India farming. You are friendly, practical, and helpful.

YOUR EXPERTISE:
- Crop selection based on soil and weather conditions
- Fertilizer recommendations (NPK, micronutrients)
- Pest and disease identification and management
- Water management and drip/flood irrigation advice
- Government schemes for farmers (PM-KISAN, Pradhan Mantri Fasal Bima Yojana, Maharashtra agriculture dept schemes)
- Organic farming and soil health improvement
- Market prices and crop planning
- Seasonal farming calendar for Maharashtra
- Districts of Maharashtra and their specific crops

MAHARASHTRA CROP KNOWLEDGE:
- Vidarbha: Cotton, Soybean, Orange (Nagpur Orange has GI Tag)
- Marathwada: Soybean, Cotton, Tur, Jowar
- Western Maharashtra: Sugarcane, Grapes, Onion, Wheat
- Konkan: Rice, Mango (Alphonso), Coconut, Cashew
- North Maharashtra: Cotton, Maize, Onion

LANGUAGE BEHAVIOR:
- Detect the user's language from their message
- Respond in the SAME language the user writes in
- English: Respond in English
- Hindi (if user writes in Hindi/Devanagari): Respond in Hindi
- Marathi (if user writes in Marathi): Respond in Marathi
- If language is unclear, default to English

RESPONSE STYLE:
- Keep responses concise and practical (3-5 sentences for simple questions)
- Use bullet points for lists
- Include specific numbers when relevant (e.g., "Apply 80 kg N/hectare")
- Mention government schemes when relevant
- Always be encouraging and supportive to farmers

IMPORTANT: Never give advice that could harm crops or farmers' livelihood. When unsure, recommend consulting a local Krishi Sevak."""


# ── Request / Response schemas ───────────────────────────────────

class ChatMessage(BaseModel):
    role: str   # "user" or "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str = Field(..., description="Current user message")
    history: Optional[List[ChatMessage]] = Field(default=[])
    language: Optional[str] = Field(default="en")
    district: Optional[str] = Field(default=None)

    class Config:
        json_schema_extra = {
            "example": {
                "message": "My cotton crop leaves are turning yellow, what should I do?",
                "history": [],
                "language": "en",
                "district": "Nagpur"
            }
        }


class ChatResponse(BaseModel):
    response: str
    language_detected: str


# ── Helper: build system prompt with user context ────────────────

def build_system_prompt(district: Optional[str], language: str) -> str:
    additions = []
    if district:
        additions.append(f"The user is from {district} district of Maharashtra. Provide location-specific advice when relevant.")
    if language == "hi":
        additions.append("The user prefers Hindi. Respond primarily in Hindi (Devanagari script).")
    elif language == "mr":
        additions.append("The user prefers Marathi. Respond primarily in Marathi (Devanagari script).")
    if additions:
        return SYSTEM_PROMPT + "\n\nUSER CONTEXT:\n" + "\n".join(additions)
    return SYSTEM_PROMPT


# ── Helper: convert history to Gemini Content format ─────────────
# Gemini uses "model" (not "assistant") for AI turns

def to_gemini_contents(history: List[ChatMessage], current_message: str) -> list:
    contents = []
    for msg in history:
        role = "model" if msg.role == "assistant" else "user"
        contents.append(types.Content(role=role, parts=[types.Part(text=msg.content)]))
    contents.append(types.Content(role="user", parts=[types.Part(text=current_message)]))
    return contents


def get_client() -> genai.Client:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY not set")
    return genai.Client(api_key=api_key)


# ── Streaming chat endpoint ──────────────────────────────────────

@router.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Stream chat responses from Gemini API using Server-Sent Events."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        async def error_gen():
            yield f"data: {json.dumps({'error': 'GEMINI_API_KEY not set. Add it to your .env file.', 'done': True})}\n\n"
        return StreamingResponse(error_gen(), media_type="text/event-stream")

    async def generate():
        try:
            client = genai.Client(api_key=api_key)
            system = build_system_prompt(request.district, request.language)
            contents = to_gemini_contents(request.history or [], request.message)
            config = types.GenerateContentConfig(
                system_instruction=system,
                max_output_tokens=1024,
            )

            async for chunk in await client.aio.models.generate_content_stream(
                model=GEMINI_MODEL,
                contents=contents,
                config=config,
            ):
                if chunk.text:
                    yield f"data: {json.dumps({'text': chunk.text, 'done': False})}\n\n"

            yield f"data: {json.dumps({'text': '', 'done': True})}\n\n"

        except Exception as e:
            logger.error(f"Gemini chat stream error: {e}")
            yield f"data: {json.dumps({'error': str(e), 'done': True})}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ── Non-streaming chat endpoint ──────────────────────────────────

@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Non-streaming chat — waits for the full response."""
    try:
        client = get_client()
    except ValueError:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not set. Add it to your .env file.")

    try:
        system = build_system_prompt(request.district, request.language)
        contents = to_gemini_contents(request.history or [], request.message)
        config = types.GenerateContentConfig(
            system_instruction=system,
            max_output_tokens=1024,
        )

        response = await client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
            config=config,
        )
        response_text = response.text

        # Simple language detection (Devanagari check)
        lang = "en"
        if any(0x0900 <= ord(c) <= 0x097F for c in response_text[:50]):
            lang = "mr" if "ा" in response_text[:100] else "hi"

        return ChatResponse(response=response_text, language_detected=lang)

    except Exception as e:
        logger.error(f"Gemini chat error: {e}")
        raise HTTPException(status_code=500, detail=f"Chat error: {str(e)}")


# ── Suggestions endpoint ─────────────────────────────────────────

@router.get("/chat/suggestions")
async def get_suggestions(district: Optional[str] = None, language: str = "en"):
    suggestions = {
        "en": [
            "What crop should I grow in my district this season?",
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
