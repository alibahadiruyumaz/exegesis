"""Shared expectations for every ``ChunkSearch``: the in-memory fake and PostgreSQL.

The fake is tested in tests/unit and the PostgreSQL search in tests/integration
(see tests/fixed_store_contract.py for why); both run these checks. A harness is
a search that can also be given laws. This module has no ``test_`` functions, so
pytest never collects it.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

import pytest

from exegesis.ingestion.ports import EMBEDDING_DIMENSION, EmbeddingIdentity
from exegesis.retrieval.ports import ChunkSearch

LAW_A = 4857
LAW_B = 6698
LAW_C = 6502
IDENTITY = EmbeddingIdentity("test-model", "1")
OTHER_IDENTITY = EmbeddingIdentity("test-model", "2")


@dataclass(frozen=True)
class SeedChunk:
    """One chunk to put into the index; its position in the law is its ``sira``."""

    madde_nolar: tuple[str, ...]
    embedding: tuple[float, ...] | None


class SearchHarness(ChunkSearch, Protocol):
    def add_law(
        self, kanun_no: int, chunks: Sequence[SeedChunk], identity: EmbeddingIdentity | None
    ) -> None: ...


def vector(x: float, y: float) -> tuple[float, ...]:
    """A unit vector in the plane of the first two components (x*x + y*y == 1)."""
    return (x, y) + (0.0,) * (EMBEDDING_DIMENSION - 2)


QUERY = vector(1.0, 0.0)
SAME = SeedChunk(("1",), vector(1.0, 0.0))  # similarity 1
CLOSE = SeedChunk(("2",), vector(0.6, 0.8))  # similarity 0.6
FAR = SeedChunk(("3",), vector(0.0, 1.0))  # similarity 0


def check_returns_the_most_similar_first_with_its_score(h: SearchHarness) -> None:
    h.add_law(LAW_A, [FAR, SAME, CLOSE], IDENTITY)

    found = h.nearest(QUERY, 5)

    assert [chunk.sira for chunk in found] == [1, 2, 0]
    assert [chunk.score for chunk in found] == pytest.approx([1.0, 0.6, 0.0], abs=1e-6)


def check_orders_ties_by_law_then_position(h: SearchHarness) -> None:
    # LAW_B is added first, so insertion order would give the wrong answer.
    h.add_law(LAW_B, [SAME], IDENTITY)
    h.add_law(LAW_A, [FAR, SAME, SAME], IDENTITY)

    found = h.nearest(QUERY, 5)

    assert [(chunk.kanun_no, chunk.sira) for chunk in found] == [
        (LAW_A, 1),
        (LAW_A, 2),
        (LAW_B, 0),
        (LAW_A, 0),
    ]


def check_returns_at_most_k(h: SearchHarness) -> None:
    h.add_law(LAW_A, [FAR, SAME, CLOSE], IDENTITY)

    assert [chunk.sira for chunk in h.nearest(QUERY, 2)] == [1, 2]


def check_leaves_out_chunks_without_an_embedding(h: SearchHarness) -> None:
    h.add_law(LAW_A, [SeedChunk(("1",), None), SAME], IDENTITY)

    assert [chunk.sira for chunk in h.nearest(QUERY, 5)] == [1]


def check_pairs_one_article_with_the_law(h: SearchHarness) -> None:
    h.add_law(LAW_B, [SeedChunk(("17/A",), SAME.embedding)], IDENTITY)

    [found] = h.nearest(QUERY, 5)

    assert (found.kanun_no, found.articles) == (LAW_B, ((LAW_B, "17/A"),))


def check_pairs_articles_with_the_law(h: SearchHarness) -> None:
    """Several or no articles per chunk: only fixed-size chunks can be like this."""
    two = SeedChunk(("17", "18"), SAME.embedding)
    none = SeedChunk((), CLOSE.embedding)
    h.add_law(LAW_B, [two, none], IDENTITY)

    found = h.nearest(QUERY, 5)

    assert [chunk.articles for chunk in found] == [((LAW_B, "17"), (LAW_B, "18")), ()]
    assert [chunk.kanun_no for chunk in found] == [LAW_B, LAW_B]


def check_reports_the_identity_of_every_law_with_chunks(h: SearchHarness) -> None:
    h.add_law(LAW_A, [SAME], IDENTITY)
    h.add_law(LAW_B, [SeedChunk(("1",), None)], None)
    h.add_law(LAW_C, [SAME], OTHER_IDENTITY)

    assert h.stored_identities() == {IDENTITY, OTHER_IDENTITY, None}


def check_ignores_the_identity_of_a_law_without_chunks(h: SearchHarness) -> None:
    h.add_law(LAW_A, [], IDENTITY)

    assert h.stored_identities() == frozenset()


def check_nothing_indexed_gives_nothing(h: SearchHarness) -> None:
    assert h.stored_identities() == frozenset()
    assert list(h.nearest(QUERY, 5)) == []
