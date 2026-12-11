from collections.abc import Callable

import pytest

from exegesis.evaluation.metrics import recall_at_k, reciprocal_rank_at_k
from exegesis.retrieval.ports import RetrievedChunk

A = (4857, "17")
B = (4857, "18")
C = (4857, "19")
OTHER = (6698, "5")


def chunk(*articles: tuple[int, str]) -> RetrievedChunk:
    # A chunk can touch no article; it still belongs to a law.
    kanun_no = articles[0][0] if articles else 4857
    return RetrievedChunk(kanun_no=kanun_no, sira=0, articles=articles, score=0.0)


def test_recall_is_the_share_of_expected_articles_found() -> None:
    retrieved = [chunk(A), chunk(OTHER), chunk(B)]

    assert recall_at_k(retrieved, {A, B, C}, k=5) == pytest.approx(2 / 3)


def test_recall_counts_every_article_of_a_multi_article_chunk() -> None:
    assert recall_at_k([chunk(A, B)], {A, B}, k=1) == 1.0


def test_recall_counts_an_article_once_when_two_chunks_hold_it() -> None:
    assert recall_at_k([chunk(A), chunk(A)], {A, B}, k=5) == 0.5


def test_recall_ignores_chunks_after_the_first_k() -> None:
    assert recall_at_k([chunk(OTHER), chunk(A)], {A}, k=1) == 0.0


def test_same_article_number_of_another_law_does_not_match() -> None:
    assert recall_at_k([chunk((6502, "17"))], {A}, k=5) == 0.0


@pytest.mark.parametrize(
    ("retrieved", "rank_value"),
    [
        ([chunk(A), chunk(OTHER)], 1.0),
        ([chunk(OTHER), chunk(A)], 0.5),
        ([chunk(OTHER), chunk(OTHER), chunk(B), chunk(A)], 1 / 3),
        ([chunk(OTHER, B)], 1.0),
        ([chunk(OTHER)], 0.0),
    ],
)
def test_reciprocal_rank_uses_the_first_chunk_with_an_expected_article(
    retrieved: list[RetrievedChunk], rank_value: float
) -> None:
    assert reciprocal_rank_at_k(retrieved, {A, B}, k=5) == pytest.approx(rank_value)


def test_reciprocal_rank_ignores_chunks_after_the_first_k() -> None:
    assert reciprocal_rank_at_k([chunk(OTHER), chunk(A)], {A}, k=1) == 0.0


@pytest.mark.parametrize("metric", [recall_at_k, reciprocal_rank_at_k])
def test_nothing_retrieved_scores_zero(metric: Callable[..., float]) -> None:
    assert metric([], {A}, k=5) == 0.0


@pytest.mark.parametrize("metric", [recall_at_k, reciprocal_rank_at_k])
@pytest.mark.parametrize("k", [0, -1])
def test_rejects_k_below_one(metric: Callable[..., float], k: int) -> None:
    with pytest.raises(ValueError, match="k must be at least 1"):
        metric([chunk(A)], {A}, k=k)


@pytest.mark.parametrize("metric", [recall_at_k, reciprocal_rank_at_k])
def test_rejects_an_empty_expected_set(metric: Callable[..., float]) -> None:
    with pytest.raises(ValueError, match="expected must not be empty"):
        metric([chunk(A)], set(), k=5)
