"""
Gemini-powered multimodal summarizer.
- Tables → concise summary with key insights
- Images → description + visual insights
- Text → returned as-is (no summarization)
"""
from __future__ import annotations
import base64
import asyncio
from langchain_core.documents import Document
from app.utils.logger import get_logger
from config import get_settings
import google.generativeai as genai

logger = get_logger(__name__)
settings = get_settings()

TABLE_PROMPT = """You are a data analyst. Analyze the following HTML table and provide:
1. A concise summary (2-3 sentences)
2. Key insights and important values
3. Any notable patterns or relationships

Table:
{table_html}

Respond with a clear, structured summary that captures all critical information."""

IMAGE_PROMPT = """You are a visual analyst. Examine this image and provide:
1. A clear description of what is shown
2. Any text or data visible in the image
3. Key visual insights and their significance

Respond with a concise but comprehensive description."""


def _build_gemini_client():
    genai.configure(api_key=settings.gemini_api_key)
    return genai.GenerativeModel(model_name="gemini-1.5-flash")


async def summarize_table(html_table: str, model=None) -> str:
    """Generate a Gemini summary for an HTML table."""
    if not html_table or not html_table.strip():
        return ""
    try:
        if model is None:
            model = _build_gemini_client()
        prompt = TABLE_PROMPT.format(table_html=html_table[:3000])
        response = await asyncio.to_thread(model.generate_content, prompt)
        return response.text.strip()
    except Exception as exc:
        logger.warning("table_summarization_failed", error=str(exc))
        return ""


async def summarize_image(image_base64: str, model=None) -> str:
    """Generate a Gemini Vision description for a base64 image."""
    if not image_base64:
        return ""
    try:
        if model is None:
            model = _build_gemini_client()

        image_bytes = base64.b64decode(image_base64)
        image_part = {"mime_type": "image/png", "data": image_bytes}

        response = await asyncio.to_thread(
            model.generate_content, [IMAGE_PROMPT, image_part]
        )
        return response.text.strip()
    except Exception as exc:
        logger.warning("image_summarization_failed", error=str(exc))
        return ""


async def summarize_chunks(docs: list[Document]) -> list[Document]:
    """
    Process all chunks and attach summaries to metadata.
    Text chunks → no change.
    Table chunks → summarize HTML table.
    Image chunks → summarize with Vision.
    """
    model = _build_gemini_client()
    tasks = []

    for doc in docs:
        content_type = doc.metadata.get("content_type", "text")
        if content_type == "table":
            html_table = doc.metadata.get("html_table", "")
            tasks.append(summarize_table(html_table, model))
        elif content_type == "image":
            image_b64 = doc.metadata.get("image_base64", "")
            tasks.append(summarize_image(image_b64, model))
        else:
            tasks.append(asyncio.sleep(0, result=""))  # no-op for text

    summaries = await asyncio.gather(*tasks, return_exceptions=True)

    enriched: list[Document] = []
    for doc, summary in zip(docs, summaries):
        if isinstance(summary, Exception):
            summary = ""
        doc.metadata["summary_text"] = summary or ""

        # For embedding: use summary if available, else original text
        if summary and doc.metadata.get("content_type") in ("table", "image"):
            embed_text = f"[{doc.metadata['content_type'].upper()}]\n{summary}"
        else:
            embed_text = doc.page_content

        doc.page_content = embed_text
        enriched.append(doc)

    table_count = sum(1 for d in enriched if d.metadata.get("content_type") == "table")
    image_count = sum(1 for d in enriched if d.metadata.get("content_type") == "image")
    logger.info(
        "summarization_complete",
        total=len(enriched),
        tables=table_count,
        images=image_count,
    )
    return enriched
