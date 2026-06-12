"""
JSON-backed document registry.
Persists document metadata to uploads/documents.json.
Thread-safe via asyncio.Lock.
"""
import json
import asyncio
from datetime import datetime
from pathlib import Path
from typing import Optional
from app.models.schemas import DocumentInfo
from app.utils.logger import get_logger
from config import get_settings

logger = get_logger(__name__)
settings = get_settings()

_REGISTRY_FILE = Path(settings.upload_dir) / "documents.json"
_lock = asyncio.Lock()


def _load_raw() -> dict:
    if _REGISTRY_FILE.exists():
        try:
            return json.loads(_REGISTRY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_raw(data: dict) -> None:
    _REGISTRY_FILE.parent.mkdir(parents=True, exist_ok=True)
    _REGISTRY_FILE.write_text(
        json.dumps(data, indent=2, default=str), encoding="utf-8"
    )


async def register_document(doc: DocumentInfo) -> None:
    """Add or update a document in the registry."""
    async with _lock:
        data = _load_raw()
        data[doc.document_id] = doc.model_dump(mode="json")
        _save_raw(data)
    logger.info("document_registered", document_id=doc.document_id, status=doc.status)


async def update_document_status(
    document_id: str,
    status: str,
    page_count: int = 0,
    chunk_count: int = 0,
    content_types: Optional[list[str]] = None,
) -> None:
    """Update processing status fields."""
    async with _lock:
        data = _load_raw()
        if document_id in data:
            data[document_id]["status"] = status
            if page_count:
                data[document_id]["page_count"] = page_count
            if chunk_count:
                data[document_id]["chunk_count"] = chunk_count
            if content_types is not None:
                data[document_id]["content_types"] = content_types
            _save_raw(data)
    logger.info("document_status_updated", document_id=document_id, status=status)


async def get_document(document_id: str) -> Optional[DocumentInfo]:
    async with _lock:
        data = _load_raw()
    raw = data.get(document_id)
    if raw:
        return DocumentInfo(**raw)
    return None


async def list_documents() -> list[DocumentInfo]:
    async with _lock:
        data = _load_raw()
    return [DocumentInfo(**v) for v in data.values()]


async def delete_document(document_id: str) -> bool:
    async with _lock:
        data = _load_raw()
        if document_id not in data:
            return False
        del data[document_id]
        _save_raw(data)
    logger.info("document_deleted", document_id=document_id)
    return True
