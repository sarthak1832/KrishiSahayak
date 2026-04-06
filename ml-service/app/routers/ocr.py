"""
KrishiSahayak - OCR Router
Extracts soil data from uploaded soil report images using Gemini Vision.
"""

import io
import json
import logging
import os
from fastapi import APIRouter, UploadFile, File, HTTPException
from pydantic import BaseModel
from typing import Optional
from google import genai
from google.genai import types
from PIL import Image

router = APIRouter()
logger = logging.getLogger(__name__)

GEMINI_MODEL = "gemini-1.5-flash"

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
    """
    Upload a soil health card / lab report image.
    Gemini Vision extracts N, P, K, pH values automatically.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(status_code=500, detail="GEMINI_API_KEY not set.")

    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are accepted.")

    image_data = await file.read()
    if len(image_data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image too large. Max 10MB.")

    try:
        # Convert to PNG bytes via PIL (normalises any image format)
        pil_image = Image.open(io.BytesIO(image_data))
        buf = io.BytesIO()
        pil_image.save(buf, format="PNG")
        png_bytes = buf.getvalue()

        client = genai.Client(api_key=api_key)
        contents = [
            types.Part.from_bytes(data=png_bytes, mime_type="image/png"),
            types.Part(text=OCR_PROMPT),
        ]

        response = await client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=contents,
        )
        response_text = response.text.strip()

        # Strip markdown fences if present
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
        logger.error(f"OCR error: {e}")
        raise HTTPException(status_code=500, detail=f"OCR processing failed: {str(e)}")
