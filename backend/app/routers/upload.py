"""
FastAPI routers for document upload and ingestion.
"""
from __future__ import annotations
import asyncio
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, UploadFile, File, BackgroundTasks, HTTPException
from app.models.schemas import UploadResponse
from app.services.document_store import register_document, update_document_status
from app.models.schemas import DocumentInfo
from app.utils.file_utils import (
    validate_upload_file,
    sanitize_filename,
    generate_document_id,
    get_upload_path,
    get_file_size,
)
from app.utils.logger import get_logger
from config import get_settings

logger = get_logger(__name__)
settings = get_settings()

router = APIRouter(prefix="/api", tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """
    Upload a document (PDF or DOCX).
    Triggers background ingestion pipeline.
    """
    # Validate
    validate_upload_file(file)

    filename = sanitize_filename(file.filename or "document")
    document_id = generate_document_id(filename)
    file_path = get_upload_path(document_id, filename)

    # Check size while reading
    content = await file.read()
    if len(content) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size: {settings.max_file_size_mb}MB",
        )

    # Save to disk
    file_path.write_bytes(content)
    logger.info("file_saved", document_id=document_id, path=str(file_path))

    # Register with "processing" status
    doc_info = DocumentInfo(
        document_id=document_id,
        filename=filename,
        status="processing",
        file_size=len(content),
        page_count=0,
        chunk_count=0,
        upload_time=datetime.utcnow(),
        content_types=[],
    )
    await register_document(doc_info)

    # Kick off ingestion in background
    background_tasks.add_task(_run_ingestion, document_id, file_path)

    return UploadResponse(
        document_id=document_id,
        filename=filename,
        status="processing",
        message="Document received. Ingestion started.",
    )


async def _run_ingestion(document_id: str, file_path: Path) -> None:
    """Background ingestion pipeline."""
    try:
        from app.rag.ingestion.parser import parse_document
        from app.rag.ingestion.chunker import chunk_elements
        from app.rag.ingestion.summarizer import summarize_chunks
        from app.rag.embeddings.gemini_embedder import embed_documents
        from app.rag.retrieval.pinecone_store import upsert_documents

        logger.info("ingestion_start", document_id=document_id)

        # Step 1: Parse
        elements = await asyncio.to_thread(parse_document, file_path)

        # Step 2: Chunk
        chunks = await asyncio.to_thread(chunk_elements, elements)
        if not chunks:
            raise ValueError("No chunks extracted from document.")

        # Step 3: Summarize (tables + images)
        chunks = await summarize_chunks(chunks)

        # Step 4: Embed
        doc_embedding_pairs = await embed_documents(chunks)

        # Step 5: Store in Pinecone
        total_upserted = await upsert_documents(doc_embedding_pairs, document_id)

        # Collect stats
        page_numbers = {int(c.metadata.get("page_number", 1)) for c in chunks}
        content_types = list({c.metadata.get("content_type", "text") for c in chunks})

        await update_document_status(
            document_id=document_id,
            status="ready",
            page_count=max(page_numbers) if page_numbers else 0,
            chunk_count=len(chunks),
            content_types=content_types,
        )

        logger.info(
            "ingestion_complete",
            document_id=document_id,
            chunks=len(chunks),
            vectors=total_upserted,
        )

    except Exception as exc:
        logger.error("ingestion_failed", document_id=document_id, error=str(exc), exc_info=True)
        await update_document_status(document_id=document_id, status="failed")
