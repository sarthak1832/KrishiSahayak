"""
KrishiSahayak - Crop Prediction Router
Handles POST /api/predict endpoint.
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, field_validator
from typing import Optional
import logging

from app.models.crop_model import CropPredictor

router = APIRouter()
logger = logging.getLogger(__name__)

# ── Predictor singleton (loads model once) ──────────────────────
predictor = CropPredictor()


# ── Request / Response schemas ──────────────────────────────────

class PredictionRequest(BaseModel):
    """
    Input data for crop prediction.
    All soil and environmental parameters required.
    """
    # Soil nutrients (kg/ha)
    N: float = Field(..., ge=0, le=300, description="Nitrogen content (kg/ha)")
    P: float = Field(..., ge=0, le=200, description="Phosphorus content (kg/ha)")
    K: float = Field(..., ge=0, le=300, description="Potassium content (kg/ha)")

    # Soil properties
    pH: float = Field(..., ge=3.0, le=10.0, description="Soil pH (3.0-10.0)")

    # Environmental
    temperature: float = Field(..., ge=5.0, le=50.0, description="Temperature (°C)")
    humidity: float = Field(..., ge=10.0, le=100.0, description="Relative humidity (%)")
    rainfall: float = Field(..., ge=50.0, le=5000.0, description="Annual rainfall (mm)")

    # Location
    district: str = Field(..., description="Maharashtra district name")

    # Optional
    top_k: Optional[int] = Field(default=3, ge=1, le=5, description="Number of top crops to return")

    @field_validator("district")
    @classmethod
    def validate_district(cls, v):
        return v.strip().title()

    class Config:
        json_schema_extra = {
            "example": {
                "N": 90,
                "P": 42,
                "K": 43,
                "pH": 6.5,
                "temperature": 28.0,
                "humidity": 65.0,
                "rainfall": 720.0,
                "district": "Pune",
                "top_k": 3
            }
        }


class CropResult(BaseModel):
    crop: str
    confidence: float
    emoji: str
    season: str
    duration_days: int
    water_need: str
    market_price_range: str
    growth_stages: list
    tips: str
    image_url: str


class PredictionResponse(BaseModel):
    success: bool
    district: str
    predictions: list
    input_summary: dict


# ── Endpoints ───────────────────────────────────────────────────

@router.post("/predict", response_model=PredictionResponse)
async def predict_crops(request: PredictionRequest):
    """
    Predict the best crops for given soil and environment conditions.

    Returns top-3 recommended crops with confidence scores and details.
    """
    try:
        logger.info(f"Prediction request for district: {request.district}")

        predictions = predictor.predict(
            N=request.N,
            P=request.P,
            K=request.K,
            pH=request.pH,
            temperature=request.temperature,
            humidity=request.humidity,
            rainfall=request.rainfall,
            district=request.district,
            top_k=request.top_k,
        )

        return PredictionResponse(
            success=True,
            district=request.district,
            predictions=predictions,
            input_summary={
                "N": request.N,
                "P": request.P,
                "K": request.K,
                "pH": request.pH,
                "temperature": request.temperature,
                "humidity": request.humidity,
                "rainfall": request.rainfall,
            }
        )

    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@router.get("/districts")
async def get_districts():
    """Return list of all supported Maharashtra districts."""
    return {
        "success": True,
        "districts": predictor.supported_districts,
        "count": len(predictor.supported_districts)
    }


@router.get("/crops")
async def get_crops():
    """Return list of all supported crops with details."""
    from app.models.crop_model import CROP_INFO
    return {
        "success": True,
        "crops": list(CROP_INFO.keys()),
        "details": CROP_INFO,
        "count": len(CROP_INFO)
    }


@router.get("/health")
async def health_check():
    """Check if prediction service is running."""
    return {
        "status": "healthy",
        "model_loaded": not predictor._demo_mode,
        "supported_crops": len(predictor.supported_crops),
        "supported_districts": len(predictor.supported_districts),
    }
