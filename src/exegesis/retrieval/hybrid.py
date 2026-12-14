"""Hybrid search: the vector and the full-text lists, fused (baseline C, ADR-0002)."""

from collections.abc import Sequence

from exegesis.retrieval.fusion import reciprocal_rank_fusion
from exegesis.retrieval.ports import RetrievedChunk, Retriever, TextSearch

# Fixed before any measurement; dev results do not change them (ADR-0002).
RRF_K = 60
CANDIDATE_DEPTH = 20


class HybridRetriever:
    """Fuses vector and full-text candidates; implements ``Retriever``."""

    def __init__(self, vector: Retriever, text: TextSearch) -> None:
        self._vector = vector
        self._text = text

    def retrieve(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        """Return at most ``k`` chunks, the best fused score first.

        Each search gives ``CANDIDATE_DEPTH`` candidates whatever ``k`` is. An
        error of either search is passed through: there is no fallback to one list.

        Raises ValueError if ``k`` is below 1.
        """
        if k < 1:
            raise ValueError(f"k must be at least 1, got {k}")
        by_vector = self._vector.retrieve(question, CANDIDATE_DEPTH)
        by_text = self._text.matching(question, CANDIDATE_DEPTH)
        return reciprocal_rank_fusion(by_vector, by_text, k, RRF_K)
