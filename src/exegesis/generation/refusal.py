"""Decides from the retrieval result alone whether to refuse before asking the model (FR-6)."""

from collections.abc import Sequence
from dataclasses import dataclass

from exegesis.retrieval.ports import RetrievedChunk


@dataclass(frozen=True, slots=True)
class RefusalPolicy:
    """Refuses when nothing was retrieved or the best score is below ``min_top_score``.

    It assumes a higher score is better, as every retriever here returns. A score
    equal to the threshold does not refuse. The threshold depends on the retriever:
    cosine similarity, ``ts_rank_cd`` and the reciprocal rank fusion sum are on
    different scales, so one value does not fit them all. The threshold has not
    been measured yet, so it has no default.
    """

    min_top_score: float

    def should_refuse(self, chunks: Sequence[RetrievedChunk]) -> bool:
        if not chunks:
            return True
        return max(chunk.score for chunk in chunks) < self.min_top_score
