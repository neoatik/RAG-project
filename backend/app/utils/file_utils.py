"""
File validation and utility helpers.
"""
import os
import uuid
import hashlib
from pathlib import Path
from fastapi import UploadFile, HTTPException
from app.utils.logger import get_logger
from config import get_settings

logger = get_logger(__name__)
settings = get_settings()


def validate_upload_file(file: UploadFile) -> None:
    """Validate file type and name."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    ext = Path(file.filename).suffix.lstrip(".").lower()
    if ext not in settings.allowed_extensions_list:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type '.{ext}'. Allowed: {settings.allowed_extensions}",
        )


def sanitize_filename(filename: str) -> str:
    """Remove unsafe characters from filename."""
    safe = "".join(c for c in filename if c.isalnum() or c in "._- ")
    return safe.strip() or "unnamed_file"


def generate_document_id(filename: str) -> str:
    """Generate a unique document ID based on filename + uuid."""
    uid = uuid.uuid4().hex[:8]
    stem = Path(filename).stem[:20].replace(" ", "_")
    return f"{stem}_{uid}"


def get_upload_path(document_id: str, filename: str) -> Path:
    """Return the full path where the file should be stored."""
    upload_dir = Path(settings.upload_dir)
    upload_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(filename).suffix
    return upload_dir / f"{document_id}{ext}"


def compute_file_hash(file_path: Path) -> str:
    """Compute MD5 hash of a file for deduplication."""
    hasher = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def get_file_size(file_path: Path) -> int:
    """Return file size in bytes."""
    return os.path.getsize(file_path)
