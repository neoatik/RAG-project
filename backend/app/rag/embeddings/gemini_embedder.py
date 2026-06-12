"""
Gemini Embedding generator.
Batches documents, retries on failure with exponential backoff.
"""
from __future__ import annotations
import asyncio
import time
from typing import Any
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)
from langchain_core.documents import Document
from app.utils.logger import get_logger
from config import get_settings
import google.generativeai as genai

logger = get_logger(__name__)
settings = get_settings()


def _configure_genai() -> None:
    genai.configure(api_key=settings.gemini_api_key)


@retry(
    stop=stop_after_attempt(5),
    wait=wait_exponential(multiplier=1, min=2, max=30),
    retry=retry_if_exception_type(Exception),
    reraise=True,
)
def _embed_batch_sync(texts: list[str]) -> list[list[float]]:
    """Embed a batch of texts synchronously with retry."""
    result = genai.embed_content(
        model=settings.embedding_model,
        content=texts,
        task_type="retrieval_document",
        output_dimensionality=settings.embedding_dimension,
    )
    return result["embedding"] if isinstance(result["embedding"][0], list) else [result["embedding"]]


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed texts in batches asynchronously."""
    _configure_genai()
    batch_size = settings.embedding_batch_size
    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        logger.info(
            "embedding_batch",
            batch=i // batch_size + 1,
            size=len(batch),
            total_batches=(len(texts) + batch_size - 1) // batch_size,
        )
        try:
            embeddings = await asyncio.to_thread(_embed_batch_sync, batch)
            all_embeddings.extend(embeddings)
        except Exception as exc:
            logger.error("embedding_batch_failed", batch_start=i, error=str(exc))
            raise

        # Small delay between batches to respect rate limits
        if i + batch_size < len(texts):
            await asyncio.sleep(0.5)

    return all_embeddings


async def embed_query(query: str) -> list[float]:
    """Embed a single query string."""
    _configure_genai()

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        reraise=True,
    )
    def _embed():
        result = genai.embed_content(
            model=settings.embedding_model,
            content=query,
            task_type="retrieval_query",
            output_dimensionality=settings.embedding_dimension,
        )
        emb = result["embedding"]
        return emb[0] if isinstance(emb[0], list) else emb

    return await asyncio.to_thread(_embed)


async def embed_documents(docs: list[Document]) -> list[tuple[Document, list[float]]]:
    """Embed a list of LangChain Documents. Returns (doc, embedding) pairs."""
    texts = [doc.page_content for doc in docs]
    embeddings = await embed_texts(texts)
    return list(zip(docs, embeddings))
