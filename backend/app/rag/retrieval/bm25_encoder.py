"""
BM25 sparse encoder using the pinecone-text library.

Provides a lazy singleton BM25Encoder pre-fitted on the MS MARCO corpus.
Used to generate sparse vectors for both document ingestion (upsert) and
query-time keyword search.
"""
from __future__ import annotations
from functools import lru_cache
from app.utils.logger import get_logger

logger = get_logger(__name__)


@lru_cache(maxsize=1)
def get_bm25_encoder():
    """
    Lazy singleton BM25Encoder.
    Uses the pre-fitted MS MARCO model — no corpus fitting needed.
    """
    from pinecone_text.sparse import BM25Encoder
    encoder = BM25Encoder.default()
    logger.info("bm25_encoder_loaded", model="ms_marco_default")
    return encoder


def encode_documents(texts: list[str]) -> list[dict]:
    """
    Encode a list of document texts into BM25 sparse vectors for indexing.

    Returns:
        List of sparse dicts: [{"indices": [...], "values": [...]}, ...]
    """
    encoder = get_bm25_encoder()
    results = encoder.encode_documents(texts)
    # pinecone-text returns objects with .indices and .values
    return [
        {"indices": list(r["indices"]), "values": list(r["values"])}
        for r in results
    ]


def encode_query(query: str) -> dict:
    """
    Encode a query string into a BM25 sparse vector for retrieval.

    Returns:
        Sparse dict: {"indices": [...], "values": [...]}
    """
    encoder = get_bm25_encoder()
    r = encoder.encode_queries(query)
    return {"indices": list(r["indices"]), "values": list(r["values"])}
