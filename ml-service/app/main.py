"""
KrishiSahayak - ML Service Entry Point
=======================================
FastAPI application that serves:
- Crop prediction API (/api/predict)
- AI Chatbot API (/api/chat, /api/chat/stream)
- OCR extraction API (/api/ocr/extract-soil)
- Health checks (/health)

Run with: uvicorn app.main:app --reload --port 8000
"""

import os
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers import predict, chat, ocr

# ── Configure logging ────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

# ── Create FastAPI app ───────────────────────────────────────────
app = FastAPI(
    title="KrishiSahayak ML Service",
    description="""
    AI Agricultural Advisory System for Maharashtra Farmers.

    Features:
    - 🌱 Crop Recommendation (Random Forest / XGBoost)
    - 🤖 AI Chatbot powered by Gemini 1.5 Flash
    - 📷 Soil Report OCR extraction
    - 📍 District-wise Maharashtra recommendations
    """,
    version="1.0.0",
    contact={
        "name": "KrishiSahayak Team",
        "email": "support@krishisahayak.in"
    }
)

# ── CORS (Cross-Origin Resource Sharing) ────────────────────────
# Allows the React frontend to call this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",     # Vite dev server
        "http://localhost:3000",     # Alternative port
        "http://localhost:80",       # Production nginx
        os.getenv("FRONTEND_URL", "http://localhost:5173"),
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Mount routers ────────────────────────────────────────────────
app.include_router(predict.router, prefix="/api", tags=["Prediction"])
app.include_router(chat.router, prefix="/api", tags=["Chatbot"])
app.include_router(ocr.router, prefix="/api", tags=["OCR"])

# ── Static files (crop images) ───────────────────────────────────
images_dir = "static/images"
os.makedirs(images_dir, exist_ok=True)
app.mount("/images", StaticFiles(directory=images_dir), name="images")


# ── Root endpoint ────────────────────────────────────────────────
@app.get("/")
async def root():
    return {
        "service": "KrishiSahayak ML Service",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "predict": "/api/predict",
            "chat": "/api/chat",
            "chat_stream": "/api/chat/stream",
            "ocr": "/api/ocr/extract-soil",
            "districts": "/api/districts",
            "crops": "/api/crops",
            "docs": "/docs",
        }
    }


@app.get("/health")
async def health():
    """Service health check."""
    api_key_set = bool(os.getenv("GEMINI_API_KEY"))
    return {
        "status": "healthy",
        "gemini_api_key_configured": api_key_set,
    }


# ── Startup event ────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    logger.info("🌾 KrishiSahayak ML Service starting...")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.warning("⚠️  GEMINI_API_KEY not set! Chatbot and OCR will not work.")
        logger.warning("   Set it with: export GEMINI_API_KEY='your-key-here'")
    else:
        logger.info("✅ GEMINI_API_KEY configured")

    logger.info("✅ ML Service ready at http://localhost:8000")
    logger.info("📚 API Docs at http://localhost:8000/docs")
