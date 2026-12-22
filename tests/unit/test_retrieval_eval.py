from collections.abc import Sequence
from dataclasses import replace
from datetime import date

import pytest

from exegesis.evaluation.gold_set import (
    ExpectedArticle,
    GoldItem,
    Split,
    Status,
    Verification,
)
from exegesis.evaluation.retrieval_eval import (
    EvalError,
    QuestionResult,
    RetrievalReport,
    run_retrieval_eval,
)
from exegesis.retrieval.ports import RetrievedChunk

A = (4857, "17")
B = (4857, "18")
OTHER = (6698, "5")


class FakeRetriever:
    """Answers from a fixed table; a question outside the table is a KeyError."""

    def __init__(self, answers: dict[str, list[tuple[int, str]]]) -> None:
        self._answers = answers

    def retrieve(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        return [
            RetrievedChunk(kanun_no=article[0], sira=0, articles=(article,), score=0.0)
            for article in self._answers[question]
        ][:k]


def item(
    question: str,
    *expected: tuple[int, str],
    split: Split = Split.DEV,
    status: Status = Status.VERIFIED,
    id: str = "q001",
) -> GoldItem:
    verified = status is Status.VERIFIED
    return GoldItem(
        id=id,
        question=question,
        split=split,
        answerable=bool(expected),
        expected=tuple(ExpectedArticle(law, article, None) for law, article in expected),
        reference_answer="answer" if expected else None,
        verification=Verification(
            status=status,
            verified_by="Ali" if verified else None,
            verified_on=date(2026, 12, 8) if verified else None,
            note=None,
        ),
        batch="day-06",
    )


def test_averages_the_metrics_over_questions() -> None:
    items = [item("first", A), item("second", A, B, id="q002")]
    # first: recall 1, rank 1. second: recall 1/2, rank 1/2.
    retriever = FakeRetriever({"first": [A], "second": [OTHER, B]})

    report = run_retrieval_eval(items, retriever)

    assert report == RetrievalReport(
        k=5,
        measured_splits=frozenset({Split.DEV}),
        recall=0.75,
        mrr=0.75,
        measured_count=2,
        unanswerable_count=0,
        draft_count=0,
        questions=(
            QuestionResult("q001", 1.0, 1.0, ((A,),), 0.0),
            QuestionResult("q002", 0.5, 0.5, ((OTHER,), (B,)), 0.0),
        ),
    )


def test_runs_only_verified_dev_questions_by_default() -> None:
    items = [
        item("dev", A),
        item("draft", A, status=Status.DRAFT),
        item("test", A, split=Split.TEST),
    ]

    report = run_retrieval_eval(items, FakeRetriever({"dev": [A]}))

    assert report.measured_count == 1
    assert report.measured_splits == {Split.DEV}


def test_counts_drafts_of_the_selected_splits_only() -> None:
    items = [
        item("dev", A),
        item("draft", A, status=Status.DRAFT),
        item("unanswerable draft", status=Status.DRAFT),
        item("test draft", A, split=Split.TEST, status=Status.DRAFT),
    ]

    report = run_retrieval_eval(items, FakeRetriever({"dev": [A]}))

    assert report.draft_count == 2


def test_measures_the_selected_splits() -> None:
    items = [item("dev", A), item("test", A, split=Split.TEST)]
    retriever = FakeRetriever({"dev": [A], "test": [OTHER]})

    report = run_retrieval_eval(items, retriever, splits={Split.DEV, Split.TEST})

    assert report.measured_splits == {Split.DEV, Split.TEST}
    assert report.recall == 0.5


def test_does_not_report_a_selected_split_with_nothing_to_measure() -> None:
    items = [item("dev", A), item("test", A, split=Split.TEST, status=Status.DRAFT)]

    report = run_retrieval_eval(items, FakeRetriever({"dev": [A]}), splits={Split.DEV, Split.TEST})

    assert report.measured_splits == {Split.DEV}
    assert report.draft_count == 1


def test_counts_unanswerable_questions_without_retrieving_them() -> None:
    items = [item("dev", A), item("unanswerable")]

    report = run_retrieval_eval(items, FakeRetriever({"dev": [A]}))

    assert report.unanswerable_count == 1
    assert report.measured_count == 1
    assert report.recall == 1.0


def test_two_paragraphs_of_one_article_count_as_one_expected_article() -> None:
    question = item("dev", A, B)
    two_paragraphs = (
        ExpectedArticle(*A, fikra_no=1),
        ExpectedArticle(*A, fikra_no=2),
        ExpectedArticle(*B, fikra_no=None),
    )

    report = run_retrieval_eval(
        [replace(question, expected=two_paragraphs)], FakeRetriever({"dev": [A]})
    )

    assert report.recall == 0.5


def test_uses_k_as_the_cutoff() -> None:
    report = run_retrieval_eval([item("dev", A)], FakeRetriever({"dev": [OTHER, A]}), k=1)

    assert report.k == 1
    assert report.recall == 0.0


@pytest.mark.parametrize(
    "items",
    [
        [],
        [item("draft", A, status=Status.DRAFT)],
        [item("unanswerable")],
        [item("test", A, split=Split.TEST)],
    ],
    ids=["empty", "only drafts", "only unanswerable", "only another split"],
)
def test_fails_when_there_is_nothing_to_measure(items: list[GoldItem]) -> None:
    with pytest.raises(EvalError, match="no verified answerable question"):
        run_retrieval_eval(items, FakeRetriever({}))
