"""Retrieval metrics for one question; definitions: ``docs/eval/gold-set.md``.

``k`` counts chunks, not articles. ``expected`` holds ``(kanun_no, madde_no)`` pairs.
"""

from collections.abc import Sequence, Set

from exegesis.retrieval.ports import RetrievedChunk


def recall_at_k(
    retrieved: Sequence[RetrievedChunk], expected: Set[tuple[int, str]], k: int
) -> float:
    """Share of the expected articles that the first ``k`` chunks hold."""
    _check(expected, k)
    found = {article for chunk in retrieved[:k] for article in chunk.articles}
    return len(expected & found) / len(expected)


def reciprocal_rank_at_k(
    retrieved: Sequence[RetrievedChunk], expected: Set[tuple[int, str]], k: int
) -> float:
    """1 / rank of the first chunk holding an expected article; 0 if none of the first ``k``."""
    _check(expected, k)
    for rank, chunk in enumerate(retrieved[:k], start=1):
        if not expected.isdisjoint(chunk.articles):
            return 1 / rank
    return 0.0


def _check(expected: Set[tuple[int, str]], k: int) -> None:
    if k < 1:
        raise ValueError(f"k must be at least 1, got {k}")
    if not expected:
        raise ValueError("expected must not be empty")
