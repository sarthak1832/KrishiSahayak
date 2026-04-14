"""
KrishiSahayak - OCR Router
Extracts soil data from uploaded soil report images using Gemini Vision.
"""

import io
import json
import logging
import os
import asyncio
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import Optional
from PIL import Image

router = APIRouter()
logger = logging.getLogger(__name__)

GEMINI_MODELS = ["gemini-2.5-flash", "gemini-2.0-flash"]
MAX_RETRIES = 2
RETRY_DELAY_BASE = 2

OCR_PROMPT = """This is a soil health card or soil lab report from India.
Extract the following values and return ONLY a JSON object:
{
  "N": <nitrogen value in kg/ha or null>,
  "P": <phosphorus value in kg/ha or null>,
  "K": <potassium value in kg/ha or null>,
  "pH": <pH value as decimal or null>,
  "organic_carbon": <OC percentage or null>,
  "confidence": <0.0 to 1.0 confidence score>,
  "raw_text": "<relevant text found>",
  "extraction_notes": "<any important notes>"
}

If values are in different units (ppm, mg/kg), convert to kg/ha where possible.
Return ONLY the JSON, no other text."""


class ExtractedSoilData(BaseModel):
    N: Optional[float] = None
    P: Optional[float] = None
    K: Optional[float] = None
    pH: Optional[float] = None
    organic_carbon: Optional[float] = None
    confidence: float = 0.0
    raw_text: str = ""
    extraction_notes: str = ""


@router.post("/ocr/extract-soil", response_model=ExtractedSoilData)
async def extract_soil_data(file: UploadFile = File(...)):
    """Upload a soil health card image. Gemini Vision extracts N, P, K, pH values."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not set.")

    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are accepted.")

    image_data = await file.read()
    if len(image_data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image too large. Max 10MB.")

    from google import genai
    from google.genai import types

    pil_image = Image.open(io.BytesIO(image_data))
    buf = io.BytesIO()
    pil_image.save(buf, format="PNG")
    png_bytes = buf.getvalue()

    client = genai.Client(api_key=api_key)
    contents = [
        types.Part.from_bytes(data=png_bytes, mime_type="image/png"),
        types.Part(text=OCR_PROMPT),
    ]

    def _is_rate_limit(err):
        s = str(err).lower()
        return "429" in s or "resource_exhausted" in s or "quota" in s

    last_error = None
    for model in GEMINI_MODELS:
        for attempt in range(MAX_RETRIES):
            try:
                response = await client.aio.models.generate_content(
                    model=model,
                    contents=contents,
                )
                response_text = response.text.strip()

                if "```" in response_text:
                    lines = response_text.split("\n")
                    response_text = "\n".join(l for l in lines if not l.startswith("```"))

                extracted = json.loads(response_text)
                return ExtractedSoilData(**extracted)

            except json.JSONDecodeError:
                logger.error("Failed to parse OCR response as JSON")
                return ExtractedSoilData(
                    confidence=0.0,
                    raw_text="Could not parse soil data",
                    extraction_notes="Please enter values manually",
                )
            except Exception as e:
                last_error = e
                if _is_rate_limit(e):
                    logger.warning(f"OCR rate limit on {model} (attempt {attempt + 1})")
                    if attempt < MAX_RETRIES - 1:
                        await asyncio.sleep(RETRY_DELAY_BASE * (attempt + 1))
                        continue
                    break
                else:
                    logger.error(f"OCR error on {model}: {e}")
                    raise HTTPException(status_code=500, detail=f"OCR processing failed: {str(e)}")

    raise HTTPException(
        status_code=429,
        detail="API rate limit reached. Please wait 1-2 minutes and try again.",
    )
