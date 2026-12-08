"""Measuring a retriever against the gold set; definitions: ``docs/eval/gold-set.md``."""

from collections.abc import Sequence, Set
from dataclasses import dataclass
from statistics import fmean

from exegesis.evaluation.gold_set import GoldItem, Split, Status
from exegesis.evaluation.metrics import recall_at_k, reciprocal_rank_at_k
from exegesis.retrieval.ports import Retriever


class EvalError(ValueError):
    """There is nothing to measure, so there is no result to report."""


@dataclass(frozen=True, slots=True)
class RetrievalReport:
    """Mean metrics of one run, and what went into them.

    ``measured_splits`` holds the splits that contributed a measured question,
    which can be fewer than the selected ones. ``unanswerable_count`` and
    ``draft_count`` count the selected questions left out of the means.
    """

    k: int
    measured_splits: frozenset[Split]
    recall: float
    mrr: float
    measured_count: int
    unanswerable_count: int
    draft_count: int


def run_retrieval_eval(
    items: Sequence[GoldItem],
    retriever: Retriever,
    k: int = 5,
    splits: Set[Split] = frozenset({Split.DEV}),
) -> RetrievalReport:
    """Return Recall@k and MRR@k over the verified answerable questions of ``splits``.

    Raises EvalError if there is no such question.
    """
    selected = [item for item in items if item.split in splits]
    verified = [item for item in selected if item.verification.status is Status.VERIFIED]
    measured = [item for item in verified if item.answerable]
    if not measured:
        names = ", ".join(sorted(splits))
        raise EvalError(f"no verified answerable question in split(s): {names}")

    recalls: list[float] = []
    reciprocal_ranks: list[float] = []
    for item in measured:
        expected = {(article.kanun_no, article.madde_no) for article in item.expected}
        retrieved = retriever.retrieve(item.question, k)
        recalls.append(recall_at_k(retrieved, expected, k))
        reciprocal_ranks.append(reciprocal_rank_at_k(retrieved, expected, k))

    return RetrievalReport(
        k=k,
        measured_splits=frozenset(item.split for item in measured),
        recall=fmean(recalls),
        mrr=fmean(reciprocal_ranks),
        measured_count=len(measured),
        unanswerable_count=len(verified) - len(measured),
        draft_count=len(selected) - len(verified),
    )
