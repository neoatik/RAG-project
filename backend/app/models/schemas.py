"""
Pydantic request/response models for the RAG API.
"""
from __future__ import annotations
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ── Upload ────────────────────────────────────────────────────────────────────

class UploadResponse(BaseModel):
    document_id: str
    filename: str
    status: str  # "processing" | "ready" | "failed"
    message: str = ""


# ── Documents ────────────────────────────────────────────────────────────────

class DocumentInfo(BaseModel):
    document_id: str
    filename: str
    status: str
    file_size: int
    page_count: int = 0
    chunk_count: int = 0
    upload_time: datetime
    content_types: list[str] = Field(default_factory=list)


class DocumentListResponse(BaseModel):
    documents: list[DocumentInfo]
    total: int


class DeleteResponse(BaseModel):
    document_id: str
    deleted: bool
    message: str = ""


# ── Chat ──────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    session_id: Optional[str] = None
    namespace: Optional[str] = None


class SourceChunk(BaseModel):
    chunk_id: str
    source_file: str
    page_number: int
    section_title: str
    content_type: str
    text_preview: str          # First 300 chars of the chunk
    relevance_score: float


class ChatResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]
    session_id: str
    question: str


# ── Streaming event (SSE payload) ────────────────────────────────────────────

class StreamEvent(BaseModel):
    type: str   # "token" | "sources" | "error" | "done"
    data: str | list | None = None
