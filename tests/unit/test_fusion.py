from dataclasses import replace

import pytest

from exegesis.retrieval.fusion import reciprocal_rank_fusion
from exegesis.retrieval.ports import RetrievedChunk


def _chunk(kanun_no: int, sira: int) -> RetrievedChunk:
    return RetrievedChunk(
        kanun_no=kanun_no, sira=sira, articles=((kanun_no, str(sira)),), score=0.5
    )


A, B, C, D = (_chunk(4857, sira) for sira in range(4))


def _places(found: list[RetrievedChunk]) -> list[tuple[int, int]]:
    return [(chunk.kanun_no, chunk.sira) for chunk in found]


def _scores(found: list[RetrievedChunk]) -> list[float]:
    return [chunk.score for chunk in found]


def test_scores_a_chunk_by_the_sum_of_its_reciprocal_ranks() -> None:
    found = reciprocal_rank_fusion([A, B, C], [B, D], k=10, rrf_k=60)

    assert _places(found) == _places([B, A, D, C])
    assert _scores(found) == pytest.approx([1 / 62 + 1 / 61, 1 / 61, 1 / 62, 1 / 63])


def test_uses_the_given_rrf_constant() -> None:
    found = reciprocal_rank_fusion([A], [], k=5, rrf_k=1)

    assert _scores(found) == pytest.approx([1 / 2])


def test_returns_a_chunk_of_both_lists_once_above_the_first_of_one_list() -> None:
    found = reciprocal_rank_fusion([A, B], [C, B], k=5, rrf_k=60)

    assert found[0] == replace(B, score=2 / 62)
    assert _places(found) == _places([B, A, C])


def test_keeps_the_order_of_the_vector_list_when_the_text_list_is_empty() -> None:
    found = reciprocal_rank_fusion([C, A], [], k=5, rrf_k=60)

    assert _places(found) == _places([C, A])
    assert _scores(found) == pytest.approx([1 / 61, 1 / 62])


def test_keeps_the_order_of_the_text_list_when_the_vector_list_is_empty() -> None:
    found = reciprocal_rank_fusion([], [C, A], k=5, rrf_k=60)

    assert _places(found) == _places([C, A])
    assert _scores(found) == pytest.approx([1 / 61, 1 / 62])


def test_returns_nothing_for_empty_lists() -> None:
    assert reciprocal_rank_fusion([], [], k=5, rrf_k=60) == []


def test_returns_at_most_k_chunks() -> None:
    found = reciprocal_rank_fusion([A, B, C], [D], k=2, rrf_k=60)

    assert _places(found) == _places([A, D])


def test_rejects_k_below_one() -> None:
    with pytest.raises(ValueError, match="k must be at least 1"):
        reciprocal_rank_fusion([A], [B], k=0, rrf_k=60)


@pytest.mark.parametrize(
    ("vector_only", "text_only"),
    [
        (_chunk(6698, 0), _chunk(4857, 0)),  # the law number would say otherwise
        (_chunk(4857, 9), _chunk(4857, 1)),  # the position would say otherwise
    ],
)
def test_puts_the_vector_chunk_first_when_one_list_each_gives_the_same_score(
    vector_only: RetrievedChunk, text_only: RetrievedChunk
) -> None:
    found = reciprocal_rank_fusion([vector_only], [text_only], k=5, rrf_k=60)

    assert _places(found) == _places([vector_only, text_only])


def test_breaks_a_tie_between_chunks_of_both_lists_by_their_vector_rank() -> None:
    first, second = _chunk(6698, 7), _chunk(4857, 7)

    # Ranks 1 and 3 against ranks 3 and 1: the same sum.
    found = reciprocal_rank_fusion([first, A, second], [second, B, first], k=2, rrf_k=60)

    assert _places(found) == _places([first, second])
