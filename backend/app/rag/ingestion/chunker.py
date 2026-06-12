"""
Chunking strategy: Chunk By Title.
Uses Unstructured's chunk_by_title to preserve semantic hierarchy.
Tables and images are always kept as atomic chunks.
"""
from __future__ import annotations
import uuid
from typing import Any
from langchain_core.documents import Document
from app.utils.logger import get_logger
from config import get_settings

logger = get_logger(__name__)
settings = get_settings()

_ATOMIC_TYPES = {"Table", "Image"}


def chunk_elements(elements: list[dict[str, Any]]) -> list[Document]:
    """
    Convert parsed elements into LangChain Documents using chunk-by-title strategy.

    - Atomic elements (Table, Image) → always single-chunk docs
    - Text elements → grouped by title, then chunked by character count
    """
    from unstructured.chunking.title import chunk_by_title
    from unstructured.documents.elements import (
        Title, NarrativeText, ListItem, Table, Image,
        FigureCaption, Header, Footer, Text,
    )

    _TYPE_MAP = {
        "Title": Title,
        "NarrativeText": NarrativeText,
        "ListItem": ListItem,
        "Table": Table,
        "Image": Image,
        "FigureCaption": FigureCaption,
        "Header": Header,
        "Footer": Footer,
        "Text": Text,
    }

    # Reconstruct unstructured elements for chunk_by_title
    unstructured_elements = []
    element_extras: dict[str, dict] = {}  # id → extras (image_base64, html_table)

    for raw in elements:
        el_type = raw["element_type"]
        cls = _TYPE_MAP.get(el_type, Text)
        try:
            el = cls(text=raw["text"] or " ")
            # Restore metadata
            meta = raw.get("metadata", {})
            el.metadata.page_number = meta.get("page_number", 1)
            el.metadata.filename = meta.get("source_file", "")
            el_id = str(el.id)
            element_extras[el_id] = {
                "image_base64": raw.get("image_base64"),
                "html_table": raw.get("html_table"),
                "element_type": el_type,
                "source_file": meta.get("source_file", ""),
                "page_number": meta.get("page_number", 1),
            }
            unstructured_elements.append(el)
        except Exception as exc:
            logger.warning("element_skip", error=str(exc), type=el_type)

    if not unstructured_elements:
        return []

    chunked = chunk_by_title(
        unstructured_elements,
        max_characters=settings.chunk_max_characters,
        new_after_n_chars=settings.new_after_n_chars,
        overlap=settings.chunk_overlap,
        combine_text_under_n_chars=500,
    )

    docs: list[Document] = []
    current_title = "Untitled Section"

    for chunk in chunked:
        chunk_id = str(uuid.uuid4())
        chunk_type = type(chunk).__name__

        # Determine page from metadata
        page_num = getattr(chunk.metadata, "page_number", 1) or 1
        source_file = getattr(chunk.metadata, "filename", "") or ""

        # Pull extras from the constituent elements
        image_b64 = None
        html_table = None
        content_type = "text"

        # Try to get extras from element id if single element chunk
        el_id = str(chunk.id) if hasattr(chunk, "id") else ""
        if el_id in element_extras:
            extras = element_extras[el_id]
            image_b64 = extras.get("image_base64")
            html_table = extras.get("html_table")
            raw_type = extras.get("element_type", "")
            if raw_type == "Table":
                content_type = "table"
            elif raw_type == "Image":
                content_type = "image"

        if chunk_type == "Title":
            current_title = str(chunk).strip() or current_title

        text = str(chunk).strip()
        if not text:
            continue

        metadata: dict[str, Any] = {
            "source_file": source_file,
            "page_number": page_num,
            "chunk_id": chunk_id,
            "section_title": current_title,
            "content_type": content_type,
            "original_text": text,
            "summary_text": "",  # filled by summarizer
            "image_base64": image_b64,
            "html_table": html_table,
        }

        docs.append(Document(page_content=text, metadata=metadata))

    logger.info(
        "chunking_complete",
        input_elements=len(elements),
        output_chunks=len(docs),
    )
    return docs
