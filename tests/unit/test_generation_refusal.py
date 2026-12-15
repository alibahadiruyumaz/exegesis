"""The refusal policy refuses when retrieval found nothing good enough to answer from."""

from exegesis.generation.refusal import RefusalPolicy
from exegesis.retrieval.ports import RetrievedChunk


def _chunk(score: float, sira: int = 0) -> RetrievedChunk:
    return RetrievedChunk(kanun_no=4857, sira=sira, articles=((4857, "17"),), score=score)


def test_refuses_when_nothing_was_retrieved() -> None:
    assert RefusalPolicy(min_top_score=0.5).should_refuse([])


def test_refuses_when_top_score_is_below_threshold() -> None:
    assert RefusalPolicy(min_top_score=0.5).should_refuse([_chunk(0.4)])


def test_does_not_refuse_when_top_score_equals_threshold() -> None:
    assert not RefusalPolicy(min_top_score=0.5).should_refuse([_chunk(0.5)])


def test_uses_best_score_not_first_chunk() -> None:
    chunks = [_chunk(0.2, sira=0), _chunk(0.9, sira=1)]

    assert not RefusalPolicy(min_top_score=0.5).should_refuse(chunks)
