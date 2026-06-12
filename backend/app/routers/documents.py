"""
Documents router: list and delete documents.
"""
from __future__ import annotations
from pathlib import Path
from fastapi import APIRouter, HTTPException
from app.models.schemas import DocumentListResponse, DeleteResponse
from app.services.document_store import list_documents, delete_document, get_document
from app.rag.retrieval.pinecone_store import delete_document_vectors
from app.utils.logger import get_logger
from config import get_settings

logger = get_logger(__name__)
settings = get_settings()

router = APIRouter(prefix="/api", tags=["documents"])


@router.get("/documents", response_model=DocumentListResponse)
async def get_documents():
    """List all uploaded documents."""
    docs = await list_documents()
    # Sort by upload time desc
    docs.sort(key=lambda d: d.upload_time, reverse=True)
    return DocumentListResponse(documents=docs, total=len(docs))


@router.get("/documents/{document_id}")
async def get_document_detail(document_id: str):
    """Get a single document's details."""
    doc = await get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")
    return doc


@router.delete("/documents/{document_id}", response_model=DeleteResponse)
async def delete_document_endpoint(document_id: str):
    """
    Delete a document:
    1. Remove from Pinecone
    2. Delete uploaded file
    3. Remove from registry
    """
    doc = await get_document(document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found.")

    # Delete vectors
    try:
        await delete_document_vectors(document_id)
    except Exception as exc:
        logger.warning("vector_delete_error", document_id=document_id, error=str(exc))

    # Delete file from disk
    try:
        upload_dir = Path(settings.upload_dir)
        for f in upload_dir.glob(f"{document_id}.*"):
            f.unlink()
    except Exception as exc:
        logger.warning("file_delete_error", document_id=document_id, error=str(exc))

    # Remove from registry
    deleted = await delete_document(document_id)

    return DeleteResponse(
        document_id=document_id,
        deleted=deleted,
        message="Document deleted successfully." if deleted else "Document not found.",
    )
