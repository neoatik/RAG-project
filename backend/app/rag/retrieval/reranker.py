"""
Cohere reranker.

Final re-ranking stage of the retrieval pipeline.
Takes the cross-query RRF output and re-ranks all candidates against the
original user question using Cohere's rerank-english-v3.0 model.

Falls back to RRF ordering (truncated to top_n) if:
  - COHERE_API_KEY is not set
  - The Cohere API call fails
"""
from __future__ import annotations
import asyncio
import cohere
from langchain_core.documents import Document
from app.utils.logger import get_logger
from config import get_settings

logger = get_logger(__name__)
settings = get_settings()

RERANK_MODEL = "rerank-english-v3.0"


def _get_cohere_client() -> cohere.Client:
    """Return a synchronous Cohere client (wrapped via asyncio.to_thread)."""
    return cohere.Client(api_key=settings.cohere_api_key)


async def cohere_rerank(
    query: str,
    docs: list[Document],
    top_n: int | None = None,
) -> list[Document]:
    """
    Re-rank documents against the original query using Cohere Rerank.

    Args:
        query: The original user question (not a sub-query).
        docs:  Documents from cross-query RRF, in RRF-score order.
        top_n: Number of top documents to return. Defaults to settings.rerank_top_n.

    Returns:
        List of Documents re-ordered by Cohere relevance score (highest first),
        truncated to top_n. Each Document's metadata gains a 'rerank_score' field.
    """
    n = top_n or settings.rerank_top_n

    if not docs:
        return []

    if not settings.cohere_api_key:
        logger.warning("cohere_key_missing", fallback="rrf_order", top_n=n)
        return docs[:n]

    try:
        co = _get_cohere_client()
        texts = [doc.page_content for doc in docs]

        response = await asyncio.to_thread(
            co.rerank,
            query=query,
            documents=texts,
            model=RERANK_MODEL,
            top_n=n,
        )

        reranked: list[Document] = []
        for result in response.results:
            original_doc = docs[result.index]
            reranked.append(
                Document(
                    page_content=original_doc.page_content,
                    metadata={
                        **original_doc.metadata,
                        "rerank_score": round(float(result.relevance_score), 4),
                        # Keep RRF score for debugging / logging
                        "rrf_score": original_doc.metadata.get("rrf_score", 0.0),
                    },
                )
            )

        logger.info(
            "cohere_rerank_complete",
            query_length=len(query),
            candidates=len(docs),
            returned=len(reranked),
        )
        return reranked

    except Exception as exc:
        logger.error(
            "cohere_rerank_failed",
            error=str(exc),
            fallback="rrf_order",
            top_n=n,
        )
        # Graceful degradation: return RRF order
        return docs[:n]
