"""
Pinecone vector store client — sparse-dense hybrid edition.

Supports:
  - Dense vector upsert + BM25 sparse vector upsert (for hybrid search)
  - Pure vector search (dense only)
  - Pure keyword search (sparse BM25 only)
  - Legacy MMR retrieval (kept for backward compatibility)
  - Delete by document_id

IMPORTANT — Index requirement:
  Sparse-dense hybrid search requires a Pinecone index created with
  metric="dotproduct". If your index uses metric="cosine", you must
  recreate it and re-ingest your documents.
"""
from __future__ import annotations
import asyncio
import math
from functools import lru_cache
from typing import Any
from langchain_core.documents import Document
from app.utils.logger import get_logger
from config import get_settings

logger = get_logger(__name__)
settings = get_settings()


@lru_cache(maxsize=1)
def _get_index():
    """Lazy singleton Pinecone index client."""
    from pinecone import Pinecone
    pc = Pinecone(api_key=settings.pinecone_api_key)
    index = pc.Index(settings.pinecone_index_name)
    logger.info("pinecone_connected", index=settings.pinecone_index_name)
    return index


# ── Upsert ────────────────────────────────────────────────────────────────────

async def upsert_documents(
    doc_embedding_pairs: list[tuple[Document, list[float]]],
    document_id: str,
    namespace: str | None = None,
) -> int:
    """
    Upsert document embeddings (dense + BM25 sparse) into Pinecone.

    Each vector is stored with:
      - values:        dense embedding (768-dim Gemini)
      - sparse_values: BM25 sparse vector (from pinecone-text)
      - metadata:      chunk text and provenance fields

    Returns the number of vectors upserted.
    """
    from app.rag.retrieval.bm25_encoder import encode_documents

    ns = namespace or settings.pinecone_namespace
    index = _get_index()

    # Generate BM25 sparse vectors for all doc texts in one batch
    texts = [doc.page_content for doc, _ in doc_embedding_pairs]
    sparse_vectors = encode_documents(texts)

    vectors = []
    for (doc, embedding), sparse_vec in zip(doc_embedding_pairs, sparse_vectors):
        meta = doc.metadata
        chunk_id = meta.get("chunk_id", "")

        pinecone_meta: dict[str, Any] = {
            "document_id": document_id,
            "source_file": str(meta.get("source_file", "")),
            "page_number": int(meta.get("page_number", 1)),
            "chunk_id": chunk_id,
            "section_title": str(meta.get("section_title", ""))[:200],
            "content_type": str(meta.get("content_type", "text")),
            "text": doc.page_content[:3000],
            "original_text": str(meta.get("original_text", ""))[:1000],
            "summary_text": str(meta.get("summary_text", ""))[:500],
        }

        vectors.append({
            "id": f"{document_id}#{chunk_id}",
            "values": embedding,
            "sparse_values": sparse_vec,   # BM25 sparse vector
            "metadata": pinecone_meta,
        })

    # Upsert in batches of 100
    batch_size = 100
    total = 0
    for i in range(0, len(vectors), batch_size):
        batch = vectors[i: i + batch_size]
        await asyncio.to_thread(
            index.upsert, vectors=batch, namespace=ns
        )
        total += len(batch)
        logger.info("pinecone_upserted", batch_start=i, count=len(batch))

    logger.info("upsert_complete", document_id=document_id, total=total, namespace=ns)
    return total


# ── Delete ─────────────────────────────────────────────────────────────────────

async def delete_document_vectors(document_id: str, namespace: str | None = None) -> None:
    """Delete all vectors for a given document_id by metadata filter."""
    ns = namespace or settings.pinecone_namespace
    index = _get_index()
    try:
        await asyncio.to_thread(
            index.delete,
            filter={"document_id": {"$eq": document_id}},
            namespace=ns,
        )
        logger.info("vectors_deleted", document_id=document_id)
    except Exception as exc:
        logger.error("vector_delete_failed", document_id=document_id, error=str(exc))


# ── Retrieval (new hybrid pipeline) ───────────────────────────────────────────

async def vector_search(
    query_embedding: list[float],
    top_k: int | None = None,
    namespace: str | None = None,
    filter_dict: dict | None = None,
) -> list[dict]:
    """
    Dense vector search — returns top_k matches ranked by cosine/dotproduct similarity.

    Args:
        query_embedding: Dense query embedding from Gemini.
        top_k:           Number of results to return.
        namespace:       Pinecone namespace.
        filter_dict:     Optional Pinecone metadata filter.

    Returns:
        List of Pinecone match dicts with 'id', 'score', 'metadata'.
    """
    k = top_k or settings.retrieval_vector_top_k
    ns = namespace or settings.pinecone_namespace
    index = _get_index()

    kwargs: dict[str, Any] = {
        "vector": query_embedding,
        "top_k": k,
        "include_metadata": True,
        "namespace": ns,
    }
    if filter_dict:
        kwargs["filter"] = filter_dict

    result = await asyncio.to_thread(index.query, **kwargs)
    # Pinecone SDK v5 returns ScoredVector model objects, not plain dicts.
    # Convert to plain dicts so downstream code (rrf.py dict(), .get(), etc.) works correctly.
    raw_matches = result.get("matches", [])
    matches = [m.to_dict() if hasattr(m, "to_dict") else m for m in raw_matches]
    logger.debug("vector_search", returned=len(matches), top_k=k)
    return matches


async def keyword_search(
    query: str,
    top_k: int | None = None,
    namespace: str | None = None,
    filter_dict: dict | None = None,
) -> list[dict]:
    """
    BM25 sparse keyword search — returns top_k matches ranked by BM25 relevance.

    Uses a zero dense vector so only the sparse BM25 scores affect ranking.

    Args:
        query:       Query string to encode with BM25.
        top_k:       Number of results to return.
        namespace:   Pinecone namespace.
        filter_dict: Optional Pinecone metadata filter.

    Returns:
        List of Pinecone match dicts with 'id', 'score', 'metadata'.
    """
    from app.rag.retrieval.bm25_encoder import encode_query

    k = top_k or settings.retrieval_keyword_top_k
    ns = namespace or settings.pinecone_namespace
    index = _get_index()

    sparse_vec = encode_query(query)
    # Zero dense vector → scoring is pure sparse (BM25)
    zero_dense = [0.0] * settings.embedding_dimension

    kwargs: dict[str, Any] = {
        "vector": zero_dense,
        "sparse_vector": sparse_vec,
        "top_k": k,
        "include_metadata": True,
        "namespace": ns,
    }
    if filter_dict:
        kwargs["filter"] = filter_dict

    result = await asyncio.to_thread(index.query, **kwargs)
    # Pinecone SDK v5 returns ScoredVector model objects, not plain dicts.
    # Convert to plain dicts so downstream code (rrf.py dict(), .get(), etc.) works correctly.
    raw_matches = result.get("matches", [])
    matches = [m.to_dict() if hasattr(m, "to_dict") else m for m in raw_matches]
    logger.debug("keyword_search", returned=len(matches), top_k=k, query=query[:60])
    return matches


# ── Legacy: query_similar / MMR (kept for backward compatibility) ──────────────

async def query_similar(
    query_embedding: list[float],
    top_k: int = 10,
    namespace: str | None = None,
    filter_dict: dict | None = None,
) -> list[dict]:
    """Standard similarity query. Returns list of match dicts. (Legacy)"""
    return await vector_search(query_embedding, top_k=top_k, namespace=namespace, filter_dict=filter_dict)


async def mmr_retrieval(
    query_embedding: list[float],
    top_k: int | None = None,
    fetch_k: int | None = None,
    lambda_mult: float | None = None,
    namespace: str | None = None,
    filter_dict: dict | None = None,
) -> list[Document]:
    """
    Max Marginal Relevance retrieval. (Legacy — retained for backward compatibility.)
    The new pipeline uses retrieval_pipeline.run_retrieval_pipeline() instead.
    """
    k = top_k or settings.retrieval_top_k
    fk = fetch_k or settings.retrieval_fetch_k
    lm = lambda_mult if lambda_mult is not None else settings.retrieval_lambda

    matches = await vector_search(query_embedding, top_k=fk, namespace=namespace, filter_dict=filter_dict)
    if not matches:
        return []

    selected = _mmr_rerank(query_embedding, matches, k=k, lambda_mult=lm)

    docs: list[Document] = []
    for match in selected:
        meta = match.get("metadata", {})
        text = meta.get("text", "")
        score = match.get("score", 0.0)
        doc = Document(
            page_content=text,
            metadata={**meta, "relevance_score": round(float(score), 4)},
        )
        docs.append(doc)

    logger.info("mmr_retrieval", returned=len(docs), fetch_k=fk, top_k=k)
    return docs


# ── Internal MMR implementation ────────────────────────────────────────────────

def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def _mmr_rerank(
    query_emb: list[float],
    candidates: list[dict],
    k: int,
    lambda_mult: float,
) -> list[dict]:
    """Pure-Python MMR implementation over Pinecone match dicts."""
    if not candidates:
        return []

    selected: list[dict] = []
    remaining = list(candidates)

    while remaining and len(selected) < k:
        best_score = -float("inf")
        best_match = None

        for match in remaining:
            rel = float(match.get("score", 0.0))
            redundancy = 0.0
            if selected:
                cand_emb = match.get("values", [])
                if cand_emb:
                    redundancy = max(
                        _cosine(cand_emb, sel.get("values", []))
                        for sel in selected
                        if sel.get("values")
                    )

            mmr_score = lambda_mult * rel - (1 - lambda_mult) * redundancy
            if mmr_score > best_score:
                best_score = mmr_score
                best_match = match

        if best_match:
            selected.append(best_match)
            remaining.remove(best_match)

    return selected
