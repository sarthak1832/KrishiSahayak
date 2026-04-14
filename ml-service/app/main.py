"""
KrishiSahayak - ML Service Entry Point
"""

import os
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from dotenv import load_dotenv

# Load .env from project root
env_path = Path(__file__).resolve().parent.parent.parent / ".env"
if env_path.exists():
    load_dotenv(env_path)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.routers import predict, chat, ocr

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    logger.info("KrishiSahayak ML Service starting...")
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY not set! Chatbot and OCR will not work.")
    else:
        logger.info("GEMINI_API_KEY configured")

    logger.info("ML Service ready at http://localhost:8000")
    logger.info("API Docs at http://localhost:8000/docs")

    # Initialize RAG and Kafka in background (non-blocking so health check passes)
    import asyncio

    async def _init_rag():
        try:
            from app.rag.knowledge_base import get_rag
            # Run in thread to avoid blocking event loop during model download
            rag = await asyncio.to_thread(get_rag)
            stats = rag.get_stats()
            logger.info(f"RAG pipeline initialized: {stats['total_documents']} documents, backend={stats['backend']}")
        except Exception as e:
            logger.warning(f"RAG pipeline init deferred: {e}")

    async def _init_kafka():
        try:
            from app.kafka.messaging import get_producer
            producer = get_producer()
            await producer.start()
            logger.info(f"Kafka messaging: available={producer._kafka_available}")
        except Exception as e:
            logger.warning(f"Kafka init skipped: {e}")

    asyncio.create_task(_init_rag())
    asyncio.create_task(_init_kafka())

    yield


app = FastAPI(
    title="KrishiSahayak ML Service",
    description="AI Agricultural Advisory System for Maharashtra Farmers.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(predict.router, prefix="/api", tags=["Prediction"])
app.include_router(chat.router, prefix="/api", tags=["Chatbot"])
app.include_router(ocr.router, prefix="/api", tags=["OCR"])

images_dir = "static/images"
os.makedirs(images_dir, exist_ok=True)
app.mount("/images", StaticFiles(directory=images_dir), name="images")


@app.get("/")
async def root():
    return {
        "service": "KrishiSahayak ML Service",
        "version": "2.0.0",
        "status": "running",
        "endpoints": {
            "predict": "/api/predict",
            "chat": "/api/chat",
            "chat_stream": "/api/chat/stream",
            "ocr": "/api/ocr/extract-soil",
            "weather": "/api/weather",
            "districts": "/api/districts",
            "crops": "/api/crops",
            "model_info": "/api/model-info",
            "docs": "/docs",
        }
    }


@app.get("/health")
async def health():
    api_key_set = bool(os.getenv("GEMINI_API_KEY"))
    return {"status": "healthy", "gemini_api_key_configured": api_key_set}


@app.get("/api/rag-info")
async def rag_info():
    """RAG pipeline status and statistics."""
    try:
        from app.rag.knowledge_base import get_rag
        rag = get_rag()
        return rag.get_stats()
    except Exception as e:
        return {"backend": "unavailable", "error": str(e)}


@app.get("/api/kafka-status")
async def kafka_status():
    """Kafka messaging status and queue statistics."""
    try:
        from app.kafka.messaging import get_producer
        producer = get_producer()
        return producer.get_stats()
    except Exception as e:
        return {"kafka_available": False, "error": str(e)}
