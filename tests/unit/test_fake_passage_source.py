"""The in-memory ``PassageSource`` fake honours the port."""

import pytest
from fake_passage_source import FakePassageSource

from exegesis.generation.models import Passage
from exegesis.generation.ports import PassageSource
from exegesis.retrieval.ports import RetrievedChunk


def _chunk(kanun_no: int, sira: int, *articles: str) -> RetrievedChunk:
    return RetrievedChunk(
        kanun_no=kanun_no,
        sira=sira,
        articles=tuple((kanun_no, madde_no) for madde_no in articles),
        score=0.5,
    )


def test_returns_one_passage_per_chunk_in_the_given_order() -> None:
    source: PassageSource = FakePassageSource({(4857, 0): "first text", (6698, 3): "second text"})

    passages = source.passages([_chunk(6698, 3, "5"), _chunk(4857, 0, "17")])

    assert passages == [
        Passage(6698, ((6698, "5"),), "second text"),
        Passage(4857, ((4857, "17"),), "first text"),
    ]


def test_keeps_every_article_a_chunk_spans() -> None:
    source = FakePassageSource({(4857, 0): "text"})

    [passage] = source.passages([_chunk(4857, 0, "26", "27")])

    assert passage.articles == ((4857, "26"), (4857, "27"))


def test_gives_nothing_for_no_chunks() -> None:
    assert FakePassageSource({}).passages([]) == []


def test_raises_lookup_error_for_an_unknown_chunk() -> None:
    source = FakePassageSource({(4857, 0): "text"})

    with pytest.raises(LookupError):
        source.passages([_chunk(4857, 1, "17")])
