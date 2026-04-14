"""
KrishiSahayak - Crop Prediction Router with Seed Varieties & Weather API
"""

import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
import httpx

from app.models.crop_model import CropPredictor

router = APIRouter()
logger = logging.getLogger(__name__)

_predictor = None

def get_predictor():
    global _predictor
    if _predictor is None:
        _predictor = CropPredictor()
    return _predictor


# ── Seed Variety Data ──────────────────────────────────────────────
SEED_VARIETIES: Dict[str, List[Dict]] = {
    "Rice": [
        {"name": "Basmati 370", "type": "Premium", "yield": "35-40 q/ha", "feature": "Long grain, aromatic"},
        {"name": "IR-64", "type": "High Yield", "yield": "50-60 q/ha", "feature": "Short duration, high yield"},
        {"name": "Sahyadri", "type": "Hybrid", "yield": "55-65 q/ha", "feature": "Disease resistant, Konkan suitable"},
        {"name": "Indrayani", "type": "Organic", "yield": "30-35 q/ha", "feature": "Traditional variety, aromatic"},
        {"name": "Sahbhagi Dhan", "type": "Drought Resistant", "yield": "25-30 q/ha", "feature": "Rainfed areas, low water"},
    ],
    "Wheat": [
        {"name": "HD-2967", "type": "High Yield", "yield": "45-55 q/ha", "feature": "Most popular, rust resistant"},
        {"name": "MACS 6222", "type": "Hybrid", "yield": "50-60 q/ha", "feature": "Maharashtra bred, high protein"},
        {"name": "Lok-1", "type": "Regional", "yield": "35-45 q/ha", "feature": "Suitable for Maharashtra rabi"},
        {"name": "Bansi", "type": "Organic", "yield": "25-30 q/ha", "feature": "Traditional, good for chapati"},
        {"name": "NI 5439", "type": "Drought Resistant", "yield": "30-40 q/ha", "feature": "Low irrigation needs"},
    ],
    "Cotton": [
        {"name": "Bt Cotton (Bollgard II)", "type": "Hybrid", "yield": "20-25 q/ha", "feature": "Bollworm resistant"},
        {"name": "Suraj", "type": "High Yield", "yield": "18-22 q/ha", "feature": "Long staple, good quality"},
        {"name": "Jayadhar", "type": "Regional", "yield": "12-15 q/ha", "feature": "Vidarbha suited, desi cotton"},
        {"name": "NH-615", "type": "Hybrid", "yield": "22-28 q/ha", "feature": "Compact plant, early maturing"},
        {"name": "Suvin", "type": "Premium", "yield": "8-10 q/ha", "feature": "Extra long staple, export quality"},
    ],
    "Sugarcane": [
        {"name": "Co-86032", "type": "High Yield", "yield": "120-150 t/ha", "feature": "Most popular in Maharashtra"},
        {"name": "CoM-0265", "type": "Hybrid", "yield": "130-160 t/ha", "feature": "High sugar, drought tolerant"},
        {"name": "VSI-434", "type": "Regional", "yield": "110-140 t/ha", "feature": "Early maturing, red rot resistant"},
        {"name": "Co-94012", "type": "Premium", "yield": "100-130 t/ha", "feature": "High sucrose content"},
        {"name": "CoC-671", "type": "Drought Resistant", "yield": "80-100 t/ha", "feature": "Water stress tolerant"},
    ],
    "Soybean": [
        {"name": "JS-335", "type": "High Yield", "yield": "25-30 q/ha", "feature": "Most popular, wide adaptability"},
        {"name": "MACS-1188", "type": "Hybrid", "yield": "28-35 q/ha", "feature": "High oil content, rust resistant"},
        {"name": "KDS-726", "type": "Regional", "yield": "22-28 q/ha", "feature": "Maharashtra bred, wilt resistant"},
        {"name": "JS-9560", "type": "Organic", "yield": "20-25 q/ha", "feature": "Good for organic farming"},
        {"name": "NRC-86", "type": "Drought Resistant", "yield": "18-22 q/ha", "feature": "Rainfed conditions"},
    ],
    "Jowar": [
        {"name": "CSH-16", "type": "Hybrid", "yield": "35-45 q/ha", "feature": "Dual purpose (grain + fodder)"},
        {"name": "Parbhani Moti", "type": "High Yield", "yield": "30-40 q/ha", "feature": "Bold grain, roti quality"},
        {"name": "M-35-1 (Dagdi)", "type": "Regional", "yield": "15-20 q/ha", "feature": "Rabi jowar, Marathwada favorite"},
        {"name": "Phule Vasudha", "type": "Organic", "yield": "20-25 q/ha", "feature": "Nutritious, traditional"},
        {"name": "CSV-216R", "type": "Drought Resistant", "yield": "18-25 q/ha", "feature": "Shoot fly resistant"},
    ],
    "Bajra": [
        {"name": "ICTP-8203", "type": "High Yield", "yield": "25-30 q/ha", "feature": "Iron-zinc biofortified"},
        {"name": "Pioneer 86M86", "type": "Hybrid", "yield": "30-40 q/ha", "feature": "Short duration, high yield"},
        {"name": "Dhanashakti", "type": "Regional", "yield": "20-25 q/ha", "feature": "Nutritious, Maharashtra suited"},
        {"name": "PRBA-1", "type": "Organic", "yield": "15-20 q/ha", "feature": "Traditional, low input"},
        {"name": "RHB-173", "type": "Drought Resistant", "yield": "18-22 q/ha", "feature": "Arid region adapted"},
    ],
    "Maize": [
        {"name": "DHM-117", "type": "Hybrid", "yield": "60-80 q/ha", "feature": "QPM, high lysine"},
        {"name": "HQPM-1", "type": "High Yield", "yield": "55-70 q/ha", "feature": "Quality protein maize"},
        {"name": "Rajkumar", "type": "Regional", "yield": "45-55 q/ha", "feature": "Yellow grain, Maharashtra suited"},
        {"name": "Nithyashree", "type": "Organic", "yield": "30-40 q/ha", "feature": "Open pollinated, seed saving"},
        {"name": "Vivek QPM-9", "type": "Drought Resistant", "yield": "35-45 q/ha", "feature": "Short duration, stress tolerant"},
    ],
    "Tur": [
        {"name": "BDN-711", "type": "High Yield", "yield": "18-22 q/ha", "feature": "Wilt resistant, bold seed"},
        {"name": "BSMR-736", "type": "Hybrid", "yield": "20-25 q/ha", "feature": "Fusarium wilt resistant"},
        {"name": "Vipula", "type": "Regional", "yield": "15-18 q/ha", "feature": "Maharashtra recommended"},
        {"name": "ICPL-87119 (Asha)", "type": "Organic", "yield": "12-15 q/ha", "feature": "Medium duration, stable"},
        {"name": "BDN-708", "type": "Drought Resistant", "yield": "10-14 q/ha", "feature": "Rainfed suitable"},
    ],
    "Gram": [
        {"name": "Vijay", "type": "High Yield", "yield": "20-25 q/ha", "feature": "Bold seed, wilt resistant"},
        {"name": "JAKI-9218", "type": "Hybrid", "yield": "22-28 q/ha", "feature": "Large seed, disease resistant"},
        {"name": "Digvijay", "type": "Regional", "yield": "18-22 q/ha", "feature": "Maharashtra bred, rabi crop"},
        {"name": "Phule Vikram", "type": "Organic", "yield": "15-18 q/ha", "feature": "Desi type, good dal quality"},
        {"name": "RSG-888", "type": "Drought Resistant", "yield": "12-16 q/ha", "feature": "Drought tolerant, early"},
    ],
    "Onion": [
        {"name": "Phule Samarth", "type": "High Yield", "yield": "300-400 q/ha", "feature": "Red onion, long storage"},
        {"name": "Bhima Super", "type": "Hybrid", "yield": "350-450 q/ha", "feature": "Kharif season, uniform bulbs"},
        {"name": "N-53", "type": "Regional", "yield": "250-350 q/ha", "feature": "Nashik type, export quality"},
        {"name": "Agrifound Dark Red", "type": "Premium", "yield": "200-300 q/ha", "feature": "Deep red, high pungency"},
        {"name": "Phule Safed", "type": "Organic", "yield": "180-250 q/ha", "feature": "White onion, mild flavor"},
    ],
    "Tomato": [
        {"name": "Abhinav", "type": "Hybrid", "yield": "500-700 q/ha", "feature": "Firm fruit, transport suitable"},
        {"name": "Pusa Ruby", "type": "High Yield", "yield": "300-400 q/ha", "feature": "Self pollinated, open field"},
        {"name": "Arka Rakshak", "type": "Regional", "yield": "400-500 q/ha", "feature": "Triple disease resistant"},
        {"name": "Pusa Early Dwarf", "type": "Organic", "yield": "200-300 q/ha", "feature": "Early, determinate type"},
        {"name": "Arka Abhed", "type": "Drought Resistant", "yield": "250-350 q/ha", "feature": "Bacterial wilt resistant"},
    ],
    "Mango": [
        {"name": "Alphonso (Hapus)", "type": "Premium", "yield": "40-50 kg/tree", "feature": "King of mangoes, Konkan GI"},
        {"name": "Kesar", "type": "High Yield", "yield": "60-80 kg/tree", "feature": "Aromatic, juice suitable"},
        {"name": "Totapuri", "type": "Regional", "yield": "100-150 kg/tree", "feature": "Processing variety, pickle"},
        {"name": "Ratna", "type": "Hybrid", "yield": "70-90 kg/tree", "feature": "Regular bearer, Konkan bred"},
        {"name": "Amrapali", "type": "Drought Resistant", "yield": "50-70 kg/tree", "feature": "Dwarf, high density planting"},
    ],
    "Grapes": [
        {"name": "Thompson Seedless", "type": "Premium", "yield": "25-30 t/ha", "feature": "Table grapes, export quality"},
        {"name": "Sharad Seedless", "type": "High Yield", "yield": "30-35 t/ha", "feature": "Black grapes, Nashik popular"},
        {"name": "Sonaka", "type": "Regional", "yield": "20-25 t/ha", "feature": "Raisin making, Sangli suited"},
        {"name": "Bangalore Blue", "type": "Organic", "yield": "15-20 t/ha", "feature": "Wine grapes, hardy vine"},
        {"name": "Tas-A-Ganesh", "type": "Hybrid", "yield": "25-30 t/ha", "feature": "Early ripening, pink color"},
    ],
    "Orange": [
        {"name": "Nagpur Santra", "type": "Premium", "yield": "80-100 kg/tree", "feature": "GI tagged, Vidarbha pride"},
        {"name": "Mosambi (Sweet Lime)", "type": "High Yield", "yield": "100-150 kg/tree", "feature": "Juice variety, year round"},
        {"name": "Nucellar Nagpur", "type": "Hybrid", "yield": "90-120 kg/tree", "feature": "Virus-free, high yield"},
        {"name": "Coorg Mandarin", "type": "Regional", "yield": "60-80 kg/tree", "feature": "Alternate bearing, sweet"},
        {"name": "Kinnow", "type": "Drought Resistant", "yield": "70-100 kg/tree", "feature": "Hardy, cold tolerant"},
    ],
}


class PredictionRequest(BaseModel):
    N: float = Field(..., ge=0, le=500, description="Nitrogen (kg/ha)")
    P: float = Field(..., ge=0, le=200, description="Phosphorus (kg/ha)")
    K: float = Field(..., ge=0, le=2500, description="Potassium (kg/ha)")
    pH: float = Field(..., ge=3.0, le=10.0, description="Soil pH")
    temperature: float = Field(..., ge=5.0, le=50.0, description="Temperature (C)")
    humidity: float = Field(..., ge=10.0, le=100.0, description="Humidity (%)")
    rainfall: float = Field(..., ge=50.0, le=5000.0, description="Rainfall (mm)")
    district: str = Field(..., description="Maharashtra district")
    top_k: Optional[int] = Field(default=3, ge=1, le=5)

    class Config:
        json_schema_extra = {
            "example": {
                "N": 90, "P": 42, "K": 43, "pH": 6.5,
                "temperature": 28.0, "humidity": 65.0,
                "rainfall": 720.0, "district": "Pune", "top_k": 3
            }
        }


class PredictionResponse(BaseModel):
    success: bool
    district: str
    predictions: list
    input_summary: dict


@router.post("/predict", response_model=PredictionResponse)
async def predict_crops(request: PredictionRequest):
    """Predict best crops with confidence, details, SHAP, and seed varieties."""
    try:
        logger.info(f"Prediction request for district: {request.district}")

        predictions = get_predictor().predict(
            N=request.N, P=request.P, K=request.K,
            pH=request.pH, temperature=request.temperature,
            humidity=request.humidity, rainfall=request.rainfall,
            district=request.district, top_k=request.top_k,
        )

        # Attach seed varieties to each prediction
        for pred in predictions:
            crop_name = pred.get("crop", "")
            pred["varieties"] = SEED_VARIETIES.get(crop_name, [
                {"name": f"{crop_name} Local", "type": "Regional", "yield": "Varies", "feature": "Locally adapted variety"},
                {"name": f"{crop_name} Hybrid", "type": "Hybrid", "yield": "Higher", "feature": "Improved hybrid variety"},
                {"name": f"{crop_name} Organic", "type": "Organic", "yield": "Moderate", "feature": "Suitable for organic farming"},
            ])

        response = PredictionResponse(
            success=True,
            district=request.district,
            predictions=predictions,
            input_summary={
                "N": request.N, "P": request.P, "K": request.K,
                "pH": request.pH, "temperature": request.temperature,
                "humidity": request.humidity, "rainfall": request.rainfall,
            }
        )

        # Publish prediction event to Kafka (non-blocking)
        try:
            from app.kafka.messaging import get_producer, TOPICS
            producer = get_producer()
            await producer.send(
                TOPICS["prediction_result"],
                payload={
                    "district": request.district,
                    "top_crop": predictions[0]["crop"] if predictions else None,
                    "confidence": predictions[0]["confidence"] if predictions else 0,
                    "input": response.input_summary,
                    "timestamp": __import__("datetime").datetime.utcnow().isoformat(),
                },
                key=request.district,
            )
        except Exception:
            pass  # Non-critical, don't fail prediction

        return response

    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@router.get("/districts")
async def get_districts():
    return {
        "success": True,
        "districts": get_predictor().supported_districts,
        "count": len(get_predictor().supported_districts)
    }


@router.get("/crops")
async def get_crops():
    from app.models.crop_model import CROP_INFO
    return {
        "success": True,
        "crops": list(CROP_INFO.keys()),
        "details": CROP_INFO,
        "count": len(CROP_INFO)
    }


@router.get("/model-info")
async def get_model_info():
    return {"success": True, **get_predictor().get_model_info()}


# ── Weather API (Open-Meteo — free, no API key) ──────────────────

DISTRICT_COORDS = {
    "Ahmednagar": (19.09, 74.73), "Akola": (20.71, 77.00), "Amravati": (20.93, 77.78),
    "Aurangabad": (19.88, 75.34), "Beed": (18.99, 75.76), "Bhandara": (21.17, 79.65),
    "Buldhana": (20.53, 76.18), "Chandrapur": (19.97, 79.30), "Dhule": (20.90, 74.78),
    "Gadchiroli": (20.18, 80.00), "Gondia": (21.46, 80.22), "Hingoli": (19.72, 77.15),
    "Jalgaon": (21.01, 75.57), "Jalna": (19.84, 75.88), "Kolhapur": (16.70, 74.24),
    "Latur": (18.40, 76.57), "Mumbai": (19.08, 72.88), "Nagpur": (21.15, 79.09),
    "Nanded": (19.15, 77.32), "Nandurbar": (21.37, 74.24), "Nashik": (20.00, 73.78),
    "Osmanabad": (18.18, 76.04), "Palghar": (19.69, 72.77), "Parbhani": (19.27, 76.77),
    "Pune": (18.52, 73.86), "Raigad": (18.52, 73.18), "Ratnagiri": (16.99, 73.30),
    "Sangli": (16.85, 74.56), "Satara": (17.68, 74.00), "Sindhudurg": (16.35, 73.75),
    "Solapur": (17.66, 75.91), "Thane": (19.22, 72.98), "Wardha": (20.74, 78.60),
    "Washim": (20.11, 77.13), "Yavatmal": (20.39, 78.12),
}


@router.get("/weather")
async def get_weather(district: str = "Pune"):
    """Get current weather for a Maharashtra district using Open-Meteo (free API)."""
    district = district.strip().title()
    coords = DISTRICT_COORDS.get(district)
    if not coords:
        raise HTTPException(status_code=400, detail=f"Unknown district: {district}")

    lat, lon = coords
    try:
        url = (
            f"https://api.open-meteo.com/v1/forecast?"
            f"latitude={lat}&longitude={lon}"
            f"&current=temperature_2m,relative_humidity_2m"
            f"&daily=precipitation_sum"
            f"&timezone=Asia/Kolkata&forecast_days=1"
        )

        async with httpx.AsyncClient(timeout=10) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            data = resp.json()

        current = data.get("current", {})
        daily = data.get("daily", {})

        # Estimate annual rainfall from daily (rough approximation from seasonal avg)
        daily_rain = (daily.get("precipitation_sum") or [0])[0]

        # Maharashtra avg annual rainfall by region
        DISTRICT_AVG_RAINFALL = {
            "Konkan": 2500, "Mumbai": 2400, "Raigad": 2800, "Ratnagiri": 3000, "Sindhudurg": 2800, "Palghar": 2200, "Thane": 2100,
            "Pune": 720, "Satara": 800, "Sangli": 550, "Kolhapur": 900, "Solapur": 500,
            "Nashik": 700, "Ahmednagar": 550, "Dhule": 600, "Nandurbar": 750, "Jalgaon": 650,
            "Aurangabad": 650, "Jalna": 600, "Beed": 550, "Latur": 700, "Osmanabad": 650, "Parbhani": 700, "Hingoli": 750, "Nanded": 800,
            "Nagpur": 1100, "Wardha": 1000, "Chandrapur": 1200, "Gadchiroli": 1400, "Bhandara": 1200, "Gondia": 1300,
            "Amravati": 850, "Akola": 750, "Buldhana": 700, "Washim": 800, "Yavatmal": 900,
        }
        annual_rainfall = DISTRICT_AVG_RAINFALL.get(district, 750)

        return {
            "success": True,
            "district": district,
            "temperature": current.get("temperature_2m", 28),
            "humidity": current.get("relative_humidity_2m", 60),
            "daily_rainfall": daily_rain,
            "annual_rainfall_avg": annual_rainfall,
            "coordinates": {"lat": lat, "lon": lon},
        }

    except httpx.HTTPError as e:
        logger.error(f"Weather API error: {e}")
        raise HTTPException(status_code=502, detail="Weather service unavailable")
    except Exception as e:
        logger.error(f"Weather error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
