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
class QuestionResult:
    """The metrics of one dev question and the articles retrieved for it.

    ``retrieved`` holds the first ``k`` chunks in rank order, each as the
    ``(kanun_no, madde_no)`` pairs it touches, possibly none. ``top_score`` is the
    best score among them, what a refusal threshold is compared with; ``None``
    when nothing was retrieved.
    """

    id: str
    recall_at_5: float
    reciprocal_rank_at_5: float
    retrieved: tuple[tuple[tuple[int, str], ...], ...]
    top_score: float | None


@dataclass(frozen=True, slots=True)
class RetrievalReport:
    """Mean metrics of one run, and what went into them.

    ``measured_splits`` holds the splits that contributed a measured question,
    which can be fewer than the selected ones. ``unanswerable_count`` and
    ``draft_count`` count the selected questions left out of the means.

    ``questions`` lists the measured dev questions, in gold set order. A test
    question is never listed, so no result of it can guide a change; when the
    test split is measured too, the means cover more than ``questions``.
    """

    k: int
    measured_splits: frozenset[Split]
    recall: float
    mrr: float
    measured_count: int
    unanswerable_count: int
    draft_count: int
    questions: tuple[QuestionResult, ...]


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
    questions: list[QuestionResult] = []
    for item in measured:
        expected = {(article.kanun_no, article.madde_no) for article in item.expected}
        retrieved = retriever.retrieve(item.question, k)
        recall = recall_at_k(retrieved, expected, k)
        reciprocal_rank = reciprocal_rank_at_k(retrieved, expected, k)
        recalls.append(recall)
        reciprocal_ranks.append(reciprocal_rank)
        if item.split is Split.DEV:
            articles = tuple(chunk.articles for chunk in retrieved[:k])
            top_score = max((chunk.score for chunk in retrieved[:k]), default=None)
            questions.append(QuestionResult(item.id, recall, reciprocal_rank, articles, top_score))

    return RetrievalReport(
        k=k,
        measured_splits=frozenset(item.split for item in measured),
        recall=fmean(recalls),
        mrr=fmean(reciprocal_ranks),
        measured_count=len(measured),
        unanswerable_count=len(verified) - len(measured),
        draft_count=len(selected) - len(verified),
        questions=tuple(questions),
    )
