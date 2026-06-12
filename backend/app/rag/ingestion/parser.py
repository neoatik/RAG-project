"""
Document parser using the Unstructured library.
Extracts atomic elements from PDF and DOCX files with full metadata.
"""
from __future__ import annotations
import base64
from pathlib import Path
from typing import Any
from app.utils.logger import get_logger

logger = get_logger(__name__)

# Element type constants
SUPPORTED_ELEMENT_TYPES = {
    "Title", "NarrativeText", "ListItem", "Table",
    "Image", "FigureCaption", "Header", "Footer",
    "Text", "CompositeElement",
}


def parse_document(file_path: Path) -> list[dict[str, Any]]:
    """
    Parse a document file and return a list of element dicts.

    Each dict contains:
        - element_type: str
        - text: str
        - metadata: dict (source, page_number, coordinates, etc.)
        - image_base64: str | None  (only for Image elements)
    """
    from unstructured.partition.auto import partition
    from unstructured.documents.elements import Image as ImageElement, Table as TableElement

    logger.info("parsing_document", file=str(file_path))

    suffix = file_path.suffix.lower()
    kwargs: dict[str, Any] = {
        "filename": str(file_path),
        "include_page_breaks": True,
        "strategy": "hi_res" if suffix == ".pdf" else "fast",
    }

    if suffix == ".pdf":
        # pdf_infer_table_structure avoids the 'multiple values for
        # infer_table_structure' TypeError — partition() passes it
        # internally to partition_pdf(), so we must not use the raw kwarg.
        kwargs["pdf_infer_table_structure"] = True
        # extract_image_block_types is the unstructured 0.16.x replacement
        # for the deprecated extract_images_in_pdf flag.
        kwargs["extract_image_block_types"] = ["Image", "Table"]

    try:
        elements = partition(**kwargs)
    except Exception as exc:
        logger.warning(
            "partition_fallback",
            file=str(file_path),
            error=str(exc),
        )
        # Fallback: fast strategy without image extraction
        kwargs.pop("pdf_infer_table_structure", None)
        kwargs["strategy"] = "fast"
        elements = partition(**kwargs)

    parsed: list[dict[str, Any]] = []

    for el in elements:
        el_type = type(el).__name__
        if el_type not in SUPPORTED_ELEMENT_TYPES:
            continue

        meta = el.metadata.to_dict() if hasattr(el.metadata, "to_dict") else {}

        entry: dict[str, Any] = {
            "element_type": el_type,
            "text": str(el).strip(),
            "metadata": {
                "source_file": file_path.name,
                "page_number": meta.get("page_number", 1),
                "coordinates": meta.get("coordinates"),
                "filename": meta.get("filename", file_path.name),
                "filetype": meta.get("filetype", suffix.lstrip(".")),
            },
            "image_base64": None,
            "html_table": None,
        }

        # Extract image bytes for vision summarization
        if isinstance(el, ImageElement):
            try:
                if hasattr(el.metadata, "image_base64") and el.metadata.image_base64:
                    entry["image_base64"] = el.metadata.image_base64
                elif hasattr(el.metadata, "image_path") and el.metadata.image_path:
                    img_path = Path(el.metadata.image_path)
                    if img_path.exists():
                        entry["image_base64"] = base64.b64encode(
                            img_path.read_bytes()
                        ).decode()
            except Exception:
                pass  # Image extraction failed — treat as text

        # Extract HTML table structure for table summarization
        if isinstance(el, TableElement):
            try:
                entry["html_table"] = meta.get("text_as_html", "")
            except Exception:
                pass

        if entry["text"] or entry["image_base64"]:
            parsed.append(entry)

    logger.info(
        "document_parsed",
        file=str(file_path),
        element_count=len(parsed),
        types=list({e["element_type"] for e in parsed}),
    )
    return parsed
