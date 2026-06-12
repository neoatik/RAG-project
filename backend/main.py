"""
FastAPI application entry point.
"""
from __future__ import annotations
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.utils.logger import setup_logging, get_logger
from app.routers import upload, documents, chat
from config import get_settings

settings = get_settings()
setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown lifecycle."""
    # Ensure upload dir exists
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    logger.info("app_startup", upload_dir=settings.upload_dir)
    yield
    logger.info("app_shutdown")


app = FastAPI(
    title="RAG Document Assistant",
    description="NotebookLM-style RAG system with Gemini + Pinecone",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ─────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(upload.router)
app.include_router(documents.router)
app.include_router(chat.router)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "RAG Document Assistant",
        "version": "1.0.0",
        "pinecone_index": settings.pinecone_index_name,
        "llm_model": settings.llm_model,
        "embedding_model": settings.embedding_model,
    }


@app.get("/")
async def root():
    return {"message": "RAG Document Assistant API", "docs": "/docs"}
