"""Shared expectations for every ``ArticleEmbeddingStore``.

The in-memory fake runs them in tests/unit; the PostgreSQL store runs the same
checks in tests/integration (see tests/fixed_store_contract.py for why the bodies
live here). This module has no ``test_`` functions, so pytest never collects it.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass

import pytest

from exegesis.ingestion.models import Chunk
from exegesis.ingestion.normalize import text_hash
from exegesis.ingestion.ports import (
    EMBEDDING_DIMENSION,
    ArticleEmbeddingStore,
    EmbeddedArticleChunk,
    StorageError,
    StoredEmbeddingState,
)

LAW_A = 9001
LAW_B = 9002
HASH = "a" * 64
OTHER_HASH = "b" * 64

ChunkKey = tuple[str, int | None]


@dataclass(frozen=True)
class Harness:
    """A store plus the things the checks need that the port does not offer.

    ``seed`` writes the law and replaces its chunks, none of them embedded, as
    ``ChunkStore.replace_law`` does. ``embeddings`` maps (madde_no, fikra_no) to the
    stored vector, or None.
    """

    store: ArticleEmbeddingStore
    seed: Callable[[int, Sequence[Chunk]], None]
    embeddings: Callable[[int], dict[ChunkKey, tuple[float, ...] | None]]


def make_chunk(kanun_no: int, madde_no: str, fikra_no: int | None, metin: str) -> Chunk:
    return Chunk(kanun_no, madde_no, fikra_no, None, metin, text_hash(metin))


def chunks_of(kanun_no: int) -> list[Chunk]:
    """A whole article and a split one, so keys with and without fikra_no occur."""
    return [
        make_chunk(kanun_no, "1", None, "alfa"),
        make_chunk(kanun_no, "2", 1, "beta"),
        make_chunk(kanun_no, "2", 2, "gama"),
    ]


def one_hot(position: int) -> tuple[float, ...]:
    """A unit vector that is 1.0 at ``position``: exact in float32."""
    return tuple(1.0 if i == position else 0.0 for i in range(EMBEDDING_DIMENSION))


def embedded(chunks: Sequence[Chunk], first: int = 0) -> list[EmbeddedArticleChunk]:
    """Give every chunk its own vector: the n-th chunk gets ``one_hot(first + n)``."""
    return [EmbeddedArticleChunk(chunk, one_hot(first + n)) for n, chunk in enumerate(chunks)]


def make_state(chunk_set_hash: str = HASH) -> StoredEmbeddingState:
    return StoredEmbeddingState(chunk_set_hash, "test-model", "1")


def check_returns_nothing_for_a_law_never_embedded(h: Harness) -> None:
    h.seed(LAW_A, chunks_of(LAW_A))

    assert h.store.stored_embedding_state(LAW_A) is None


def check_write_stores_each_embedding_on_its_chunk_and_the_state(h: Harness) -> None:
    chunks = chunks_of(LAW_A)
    h.seed(LAW_A, chunks)

    # Reversed: an embedding belongs to its chunk's key, not to a position.
    h.store.write_embeddings(LAW_A, embedded(chunks)[::-1], make_state())

    assert h.embeddings(LAW_A) == {
        ("1", None): one_hot(0),
        ("2", 1): one_hot(1),
        ("2", 2): one_hot(2),
    }
    assert h.store.stored_embedding_state(LAW_A) == make_state()


def check_state_is_gone_when_the_chunks_were_rewritten(h: Harness) -> None:
    chunks = chunks_of(LAW_A)
    h.seed(LAW_A, chunks)
    h.store.write_embeddings(LAW_A, embedded(chunks), make_state())

    h.seed(LAW_A, chunks)

    assert h.store.stored_embedding_state(LAW_A) is None


def _assert_rejected_without_change(h: Harness, bad: Sequence[Chunk]) -> None:
    """Embed the law, then try a write of ``bad`` and expect nothing to move."""
    chunks = chunks_of(LAW_A)
    h.seed(LAW_A, chunks)
    h.store.write_embeddings(LAW_A, embedded(chunks), make_state())
    before = h.embeddings(LAW_A)

    with pytest.raises(StorageError):
        h.store.write_embeddings(LAW_A, embedded(bad, first=10), make_state(OTHER_HASH))

    assert h.embeddings(LAW_A) == before
    assert h.store.stored_embedding_state(LAW_A) == make_state()


def check_write_is_rejected_when_a_stored_chunk_is_not_given(h: Harness) -> None:
    # Every given chunk matches a row: only the count shows that one is missing.
    _assert_rejected_without_change(h, chunks_of(LAW_A)[:2])


def check_write_is_rejected_when_a_chunk_is_given_twice(h: Harness) -> None:
    # A, A, B for stored A, B, C: the count is right and each one matches a row.
    a, b, _ = chunks_of(LAW_A)
    _assert_rejected_without_change(h, [a, a, b])


def check_write_is_rejected_when_a_chunk_key_is_not_stored(h: Harness) -> None:
    # The count is right and the first two match: the third has no row.
    _assert_rejected_without_change(
        h, [*chunks_of(LAW_A)[:2], make_chunk(LAW_A, "3", None, "gama")]
    )


def check_write_is_rejected_when_a_chunk_text_differs(h: Harness) -> None:
    # Right count and keys: the vector would belong to a text that is not stored.
    _assert_rejected_without_change(h, [*chunks_of(LAW_A)[:2], make_chunk(LAW_A, "2", 2, "delta")])


def check_write_leaves_the_other_law_alone(h: Harness) -> None:
    h.seed(LAW_A, chunks_of(LAW_A))
    h.seed(LAW_B, chunks_of(LAW_B))

    h.store.write_embeddings(LAW_A, embedded(chunks_of(LAW_A)), make_state())

    assert set(h.embeddings(LAW_B).values()) == {None}
    assert h.store.stored_embedding_state(LAW_B) is None
