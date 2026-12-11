"""Shared expectations for every ``FixedChunkStore``: the in-memory fake and PostgreSQL.

The fixtures live in tests/integration/conftest.py, which tests/unit cannot see, and
its autouse ``clean`` fixture needs a database for every test in that folder. One
file parametrized with the fake and PostgreSQL would therefore need a database even
for the fake. As with ``ChunkStore``, the fake is tested in tests/unit, the
PostgreSQL store in tests/integration, and the test bodies live here so that both
run the same checks. This module has no ``test_`` functions, so pytest never
collects it.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date

import pytest

from exegesis.ingestion.fixed_chunker import FixedChunk, chunk_fixed
from exegesis.ingestion.models import Article
from exegesis.ingestion.normalize import text_hash
from exegesis.ingestion.ports import (
    EMBEDDING_DIMENSION,
    EmbeddedChunk,
    FixedChunkStore,
    StorageError,
    StoredFixedState,
)

LAW_A = 9001
LAW_B = 9002
HASH = "a" * 64
OTHER_HASH = "b" * 64
SIZE = 60
OVERLAP = 20

# (sira, start, end, metin, metin_hash, article numbers) of one stored chunk.
StoredChunk = tuple[int, int, int, str, str, tuple[str, ...]]


@dataclass(frozen=True)
class Harness:
    """A store plus the things the checks need that the port does not offer."""

    store: FixedChunkStore
    add_law: Callable[[int], None]
    chunks: Callable[[int], list[StoredChunk]]
    embeddings: Callable[[int], list[tuple[float, ...]]]


def make_article(kanun_no: int, madde_no: str, *blocks: str) -> Article:
    return Article(
        kanun_no=kanun_no,
        kanun_adi="Örnek Kütüphane Kanunu",
        madde_no=madde_no,
        bolum=None,
        paragraphs=blocks,
        resmi_gazete_tarihi=date(2000, 1, 1),
        metin_hash=text_hash("\n".join(blocks)),
    )


def chunks_of(kanun_no: int) -> list[FixedChunk]:
    """Chunks of an invented three-article law; some of them span two articles."""
    articles = [
        make_article(kanun_no, "1", " ".join(["alfa"] * 12)),
        make_article(kanun_no, "2", " ".join(["beta"] * 12)),
        make_article(kanun_no, "3", " ".join(["gama"] * 12)),
    ]
    return chunk_fixed(articles, size=SIZE, overlap=OVERLAP)


def one_hot(position: int) -> tuple[float, ...]:
    """A unit vector that is 1.0 at ``position``: exact in float32, different per chunk."""
    return tuple(1.0 if i == position else 0.0 for i in range(EMBEDDING_DIMENSION))


def embedded(chunks: list[FixedChunk]) -> list[EmbeddedChunk]:
    """Give every chunk its own embedding (the n-th chunk gets ``one_hot(n)``)."""
    return [EmbeddedChunk(chunk, one_hot(n)) for n, chunk in enumerate(chunks)]


def as_stored(chunk: FixedChunk) -> StoredChunk:
    return (
        chunk.sira,
        chunk.start,
        chunk.end,
        chunk.metin,
        chunk.metin_hash,
        tuple(madde_no for _, madde_no in chunk.articles),
    )


def make_state(
    chunk_set_hash: str = HASH, model: str | None = "test-model", revision: str | None = "1"
) -> StoredFixedState:
    return StoredFixedState(chunk_set_hash, SIZE, OVERLAP, model, revision)


def check_returns_nothing_for_a_law_never_stored(h: Harness) -> None:
    assert h.store.stored_fixed_state(LAW_A) is None


def check_state_is_reported_after_replace(h: Harness) -> None:
    h.add_law(LAW_A)

    h.store.replace_fixed_chunks(LAW_A, embedded(chunks_of(LAW_A)), make_state())

    assert h.store.stored_fixed_state(LAW_A) == make_state()


def check_embedding_identity_is_reported_when_both_parts_are_set(h: Harness) -> None:
    h.add_law(LAW_A)
    state = make_state(model="bge-m3", revision="5617a9f")

    h.store.replace_fixed_chunks(LAW_A, embedded(chunks_of(LAW_A)), state)

    assert h.store.stored_fixed_state(LAW_A) == state


def check_half_filled_embedding_identity_is_rejected(h: Harness) -> None:
    h.add_law(LAW_A)

    for state in (make_state(model="bge-m3", revision=None), make_state(model=None, revision="1")):
        with pytest.raises(StorageError):
            h.store.replace_fixed_chunks(LAW_A, embedded(chunks_of(LAW_A)), state)

    assert h.store.stored_fixed_state(LAW_A) is None
    assert h.chunks(LAW_A) == []


def check_replace_without_an_embedding_identity_is_rejected(h: Harness) -> None:
    h.add_law(LAW_A)

    with pytest.raises(StorageError):
        h.store.replace_fixed_chunks(
            LAW_A, embedded(chunks_of(LAW_A)), make_state(model=None, revision=None)
        )

    assert h.store.stored_fixed_state(LAW_A) is None
    assert h.chunks(LAW_A) == []


def check_embeddings_are_stored_with_their_chunks(h: Harness) -> None:
    h.add_law(LAW_A)
    chunks = embedded(chunks_of(LAW_A))
    assert len({e.embedding for e in chunks}) == len(chunks) >= 3

    h.store.replace_fixed_chunks(LAW_A, chunks, make_state())

    assert h.embeddings(LAW_A) == [e.embedding for e in chunks]


def check_replace_keeps_chunks_in_order_with_their_articles(h: Harness) -> None:
    h.add_law(LAW_A)
    chunks = chunks_of(LAW_A)
    assert len(chunks) >= 3
    assert any(len(chunk.articles) > 1 for chunk in chunks), "the law needs a spanning chunk"

    h.store.replace_fixed_chunks(LAW_A, embedded(chunks), make_state())

    assert h.chunks(LAW_A) == [as_stored(chunk) for chunk in chunks]


def check_replace_removes_the_previous_chunks_of_that_law_only(h: Harness) -> None:
    h.add_law(LAW_A)
    h.add_law(LAW_B)
    h.store.replace_fixed_chunks(LAW_A, embedded(chunks_of(LAW_A)), make_state())
    h.store.replace_fixed_chunks(LAW_B, embedded(chunks_of(LAW_B)), make_state())
    other_before = h.chunks(LAW_B)
    fewer = chunks_of(LAW_A)[:1]

    h.store.replace_fixed_chunks(LAW_A, embedded(fewer), make_state(OTHER_HASH))

    assert h.chunks(LAW_A) == [as_stored(chunk) for chunk in fewer]
    assert h.store.stored_fixed_state(LAW_A) == make_state(OTHER_HASH)
    assert h.chunks(LAW_B) == other_before
    assert h.store.stored_fixed_state(LAW_B) == make_state()


def check_replace_with_no_chunks_still_stores_the_state(h: Harness) -> None:
    h.add_law(LAW_A)
    h.store.replace_fixed_chunks(LAW_A, embedded(chunks_of(LAW_A)), make_state())

    h.store.replace_fixed_chunks(LAW_A, [], make_state(OTHER_HASH))

    assert h.chunks(LAW_A) == []
    assert h.store.stored_fixed_state(LAW_A) == make_state(OTHER_HASH)


def check_a_chunk_touching_no_article_keeps_an_empty_article_list(h: Harness) -> None:
    h.add_law(LAW_A)
    # 1000 articles without text, then one with text: the first window is only
    # line breaks, so it touches no article (chunk_fixed's default size is 1000).
    articles = [make_article(LAW_A, str(n)) for n in range(1000)]
    articles.append(make_article(LAW_A, "1000", "kelime"))
    chunks = chunk_fixed(articles)
    assert chunks[0].articles == (), "the precondition: a chunk that touches no article"

    h.store.replace_fixed_chunks(LAW_A, embedded(chunks), make_state())

    assert h.chunks(LAW_A) == [as_stored(chunk) for chunk in chunks]
    assert h.chunks(LAW_A)[0][5] == ()
