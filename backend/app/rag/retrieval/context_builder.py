"""
Context builder: assembles the prompt context window from retrieved chunks.
"""
from __future__ import annotations
from langchain_core.documents import Document
from app.models.schemas import SourceChunk


def build_context(docs: list[Document]) -> tuple[str, list[SourceChunk]]:
    """
    Build context string and source chunk list from retrieved documents.

    Returns:
        (context_string, source_chunks)
    """
    context_parts: list[str] = []
    sources: list[SourceChunk] = []

    seen_chunks: set[str] = set()

    for i, doc in enumerate(docs, start=1):
        meta = doc.metadata
        chunk_id = meta.get("chunk_id", f"chunk_{i}")

        if chunk_id in seen_chunks:
            continue
        seen_chunks.add(chunk_id)

        source_file = meta.get("source_file", "unknown")
        page_number = int(meta.get("page_number", 1))
        section_title = meta.get("section_title", "")
        content_type = meta.get("content_type", "text")
        text = doc.page_content.strip()
        score = float(meta.get("relevance_score", 0.0))

        # Build context block with source reference
        header = f"[Source {i}] {source_file} | Page {page_number}"
        if section_title:
            header += f" | Section: {section_title}"
        if content_type != "text":
            header += f" | Type: {content_type.upper()}"

        context_parts.append(f"{header}\n{text}")

        # Build source chunk for API response
        sources.append(
            SourceChunk(
                chunk_id=chunk_id,
                source_file=source_file,
                page_number=page_number,
                section_title=section_title,
                content_type=content_type,
                text_preview=text[:300].rstrip() + ("…" if len(text) > 300 else ""),
                relevance_score=score,
            )
        )

    context_string = "\n\n---\n\n".join(context_parts)
    return context_string, sources
