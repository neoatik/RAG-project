"""
Retrieval pipeline orchestrator.

Implements the full multi-query → hybrid search → dual-layer RRF → Cohere rerank pipeline:

  Original question
      └─► generate_queries()              → [q1, q2, q3]
            │
            ├─ q1 → vector_search()  ┐
            │       keyword_search() ─┴─► RRF(per-query) → chunks_1
            │
            ├─ q2 → vector_search()  ┐
            │       keyword_search() ─┴─► RRF(per-query) → chunks_2
            │
            └─ q3 → vector_search()  ┐
                    keyword_search() ─┴─► RRF(per-query) → chunks_3
                                               │
                                         RRF(cross-query)
                                               │
                                       cohere_rerank(question)
                                               │
                                        final top-N docs
"""
from __future__ import annotations
import asyncio
from langchain_core.documents import Document
from app.rag.retrieval.multi_query import generate_queries
from app.rag.retrieval.pinecone_store import vector_search, keyword_search
from app.rag.retrieval.rrf import reciprocal_rank_fusion
from app.rag.retrieval.reranker import cohere_rerank
from app.rag.embeddings.gemini_embedder import embed_query
from app.utils.logger import get_logger
from config import get_settings

logger = get_logger(__name__)
settings = get_settings()


async def _search_for_query(
    query: str,
    namespace: str | None,
) -> list[dict]:
    """
    Run keyword search and vector search concurrently for a single sub-query,
    then fuse them with per-query RRF.

    Returns: RRF-fused match list for this sub-query.
    """
    # Embed the sub-query for vector search
    query_embedding = await embed_query(query)

    # Run keyword + vector search in parallel
    keyword_results, vector_results = await asyncio.gather(
        keyword_search(query, top_k=settings.retrieval_keyword_top_k, namespace=namespace),
        vector_search(query_embedding, top_k=settings.retrieval_vector_top_k, namespace=namespace),
    )

    logger.info(
        "per_query_search_done",
        query=query[:80],
        keyword_hits=len(keyword_results),
        vector_hits=len(vector_results),
    )

    # Per-query RRF: fuse keyword + vector results
    fused = reciprocal_rank_fusion(
        [keyword_results, vector_results],
        k=settings.rrf_k,
    )

    logger.info("per_query_rrf", query=query[:80], fused_count=len(fused))
    return fused


def _matches_to_documents(matches: list[dict]) -> list[Document]:
    """Convert Pinecone match dicts to LangChain Document objects."""
    docs: list[Document] = []
    for match in matches:
        meta = match.get("metadata", {})
        text = meta.get("text", "")
        if not text:
            continue
        doc = Document(
            page_content=text,
            metadata={
                **meta,
                "relevance_score": round(float(match.get("score", 0.0)), 4),
                "rrf_score": round(float(match.get("rrf_score", 0.0)), 6),
            },
        )
        docs.append(doc)
    return docs


async def run_retrieval_pipeline(
    question: str,
    namespace: str | None = None,
) -> list[Document]:
    """
    Full retrieval pipeline — entry point called from the chat router.

    Steps:
      1. Generate N sub-queries from the original question (Gemini LLM)
      2. For each sub-query: run keyword search + vector search concurrently
      3. Per-query RRF: fuse keyword + vector results for each sub-query
      4. Cross-query RRF: fuse all per-query results into one ranked list
      5. Cohere rerank: re-rank against the original question
      6. Return top-N Documents

    Args:
        question:  Original user question.
        namespace: Pinecone namespace (optional).

    Returns:
        List of Documents, sorted by Cohere rerank score (highest first).
    """
    logger.info("retrieval_pipeline_start", question=question[:100])

    # ── Step 1: Generate sub-queries ──────────────────────────────────────────
    sub_queries = await generate_queries(question)
    logger.info("sub_queries", queries=sub_queries)

    # ── Step 2+3: Hybrid search + per-query RRF for all sub-queries ───────────
    # Run all sub-queries concurrently (each already runs keyword+vector in parallel)
    per_query_results: list[list[dict]] = await asyncio.gather(
        *[_search_for_query(q, namespace) for q in sub_queries]
    )

    # ── Step 4: Cross-query RRF ────────────────────────────────────────────────
    # Filter out empty per-query results before fusing
    non_empty = [r for r in per_query_results if r]
    if not non_empty:
        logger.warning("retrieval_pipeline_no_results")
        return []

    cross_fused = reciprocal_rank_fusion(non_empty, k=settings.rrf_k)
    logger.info("cross_query_rrf", total_unique_chunks=len(cross_fused))

    # Convert to Documents for reranking
    candidate_docs = _matches_to_documents(cross_fused)

    if not candidate_docs:
        logger.warning("retrieval_pipeline_no_docs_after_conversion")
        return []

    # ── Step 5: Cohere rerank ─────────────────────────────────────────────────
    final_docs = await cohere_rerank(
        query=question,
        docs=candidate_docs,
        top_n=settings.rerank_top_n,
    )

    logger.info(
        "retrieval_pipeline_complete",
        sub_queries=len(sub_queries),
        candidates_before_rerank=len(candidate_docs),
        final_docs=len(final_docs),
    )
    return final_docs
