"""
Reciprocal Rank Fusion (RRF) implementation.

Used at two levels in the retrieval pipeline:
  1. Per-query fusion  — merges keyword search + vector search results for each sub-query
  2. Cross-query fusion — merges the 3 per-query RRF outputs into a single ranked list

Formula: score(d) = Σ  1 / (k + rank(d))
Reference: Cormack, Clarke & Buettcher (SIGIR 2009)
"""
from __future__ import annotations
from collections import defaultdict


def reciprocal_rank_fusion(
    ranked_lists: list[list[dict]],
    k: int = 60,
) -> list[dict]:
    """
    Merge multiple ranked result lists using Reciprocal Rank Fusion.

    Args:
        ranked_lists: List of ranked result lists.
                      Each item must be a dict with at least an 'id' key.
                      Items earlier in the list have higher rank (rank=1 is best).
        k: RRF smoothing constant. Standard value is 60 (from original paper).
           Higher k reduces the impact of top-ranked items.

    Returns:
        Single merged list sorted by RRF score descending.
        Each item is the original match dict plus a 'rrf_score' field.
        The 'score' field is overwritten with the RRF score for downstream compatibility.
    """
    rrf_scores: dict[str, float] = defaultdict(float)
    doc_registry: dict[str, dict] = {}  # doc_id → best match dict

    for ranked_list in ranked_lists:
        for rank, match in enumerate(ranked_list, start=1):
            doc_id = match.get("id", "")
            if not doc_id:
                continue
            rrf_scores[doc_id] += 1.0 / (k + rank)
            # Register the first occurrence of each doc (or any — metadata is same)
            if doc_id not in doc_registry:
                doc_registry[doc_id] = match

    # Sort by accumulated RRF score descending
    sorted_ids = sorted(rrf_scores.keys(), key=lambda d: rrf_scores[d], reverse=True)

    merged: list[dict] = []
    for doc_id in sorted_ids:
        match = dict(doc_registry[doc_id])  # shallow copy
        match["rrf_score"] = round(rrf_scores[doc_id], 6)
        match["score"] = match["rrf_score"]  # normalise score field
        merged.append(match)

    return merged
