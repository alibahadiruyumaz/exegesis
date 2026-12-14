"""Reciprocal rank fusion of the vector and the full-text lists (ADR-0002)."""

from collections.abc import Sequence
from dataclasses import replace
from math import inf

from exegesis.retrieval.ports import RetrievedChunk


def reciprocal_rank_fusion(
    vector: Sequence[RetrievedChunk], text: Sequence[RetrievedChunk], k: int, rrf_k: int
) -> list[RetrievedChunk]:
    """Merge two ranked lists and return at most ``k`` chunks, the best first.

    A chunk is identified by ``(kanun_no, sira)`` and scores the sum of
    ``1 / (rrf_k + rank)`` over the lists holding it, ranks starting at 1. The
    returned chunks carry that sum as their ``score``. Equal scores are ordered
    by rank in ``vector`` (a chunk missing there comes last), then ``kanun_no``,
    then ``sira``.

    Raises ValueError if ``k`` is below 1.
    """
    if k < 1:
        raise ValueError(f"k must be at least 1, got {k}")

    chunks: dict[tuple[int, int], RetrievedChunk] = {}
    scores: dict[tuple[int, int], float] = {}
    for ranking in (vector, text):
        for rank, chunk in enumerate(ranking, start=1):
            key = (chunk.kanun_no, chunk.sira)
            chunks[key] = chunk
            scores[key] = scores.get(key, 0.0) + 1 / (rrf_k + rank)

    vector_ranks = {(c.kanun_no, c.sira): rank for rank, c in enumerate(vector, start=1)}
    # A key is (kanun_no, sira), so it is also the last tie-break.
    best = sorted(scores, key=lambda key: (-scores[key], vector_ranks.get(key, inf), key))
    return [replace(chunks[key], score=scores[key]) for key in best[:k]]
