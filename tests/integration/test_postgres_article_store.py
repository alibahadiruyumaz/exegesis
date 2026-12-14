"""Article embedding storage against a real PostgreSQL test database.

Shared expectations (tests/article_store_contract.py) run against
``PostgresArticleEmbeddingStore``; the tests below are about PostgreSQL itself:
the schema, the foreign key, transactions and ``ingested_at``.
"""

from collections.abc import Sequence
from datetime import date, datetime
from typing import cast

import psycopg
import pytest
from article_store_contract import (
    LAW_A,
    ChunkKey,
    Harness,
    check_returns_nothing_for_a_law_never_embedded,
    check_state_is_gone_when_the_chunks_were_rewritten,
    check_write_is_rejected_when_a_chunk_is_given_twice,
    check_write_is_rejected_when_a_chunk_key_is_not_stored,
    check_write_is_rejected_when_a_chunk_text_differs,
    check_write_is_rejected_when_a_stored_chunk_is_not_given,
    check_write_leaves_the_other_law_alone,
    check_write_stores_each_embedding_on_its_chunk_and_the_state,
    chunks_of,
    embedded,
    make_state,
)

from exegesis.infrastructure.postgres import PostgresArticleEmbeddingStore, PostgresChunkStore
from exegesis.ingestion.models import Chunk, LawSource
from exegesis.ingestion.ports import StorageError

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

_EMBEDDING_ROWS = "SELECT madde_no, fikra_no, embedding::text FROM chunks WHERE kanun_no = %s"
_COUNT_SETS = "SELECT count(*) FROM chunks_sets"
_INGESTED_AT = "SELECT ingested_at FROM chunks_sets WHERE kanun_no = %s"
_DELETE_LAW = "DELETE FROM laws WHERE kanun_no = %s"


def seed_law(conn: Connection, kanun_no: int, chunks: Sequence[Chunk]) -> None:
    source = LawSource(
        kanun_no=kanun_no,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
        kaynak_tarihi=date(2026, 12, 2),
        text_sha256="c" * 64,
    )
    PostgresChunkStore(conn).replace_law(source, chunks, "a" * 64, 1500)


def stored_embeddings(conn: Connection, kanun_no: int) -> dict[ChunkKey, tuple[float, ...] | None]:
    """The vectors as PostgreSQL holds them (pgvector prints ``[1,0,...]``)."""
    rows = conn.execute(_EMBEDDING_ROWS, (kanun_no,)).fetchall()
    return {
        (str(madde), cast(int | None, fikra)): None
        if vector is None
        else tuple(float(x) for x in str(vector).strip("[]").split(","))
        for madde, fikra, vector in rows
    }


@pytest.fixture
def store(conn: Connection) -> PostgresArticleEmbeddingStore:
    return PostgresArticleEmbeddingStore(conn)


@pytest.fixture
def harness(conn: Connection, store: PostgresArticleEmbeddingStore) -> Harness:
    return Harness(
        store=store,
        seed=lambda kanun_no, chunks: seed_law(conn, kanun_no, chunks),
        embeddings=lambda kanun_no: stored_embeddings(conn, kanun_no),
    )


def test_returns_nothing_for_a_law_never_embedded(harness: Harness) -> None:
    check_returns_nothing_for_a_law_never_embedded(harness)


def test_write_stores_each_embedding_on_its_chunk_and_the_state(harness: Harness) -> None:
    check_write_stores_each_embedding_on_its_chunk_and_the_state(harness)


def test_state_is_gone_when_the_chunks_were_rewritten(harness: Harness) -> None:
    check_state_is_gone_when_the_chunks_were_rewritten(harness)


def test_write_is_rejected_when_a_stored_chunk_is_not_given(harness: Harness) -> None:
    check_write_is_rejected_when_a_stored_chunk_is_not_given(harness)


def test_write_is_rejected_when_a_chunk_is_given_twice(harness: Harness) -> None:
    check_write_is_rejected_when_a_chunk_is_given_twice(harness)


def test_write_is_rejected_when_a_chunk_key_is_not_stored(harness: Harness) -> None:
    check_write_is_rejected_when_a_chunk_key_is_not_stored(harness)


def test_write_is_rejected_when_a_chunk_text_differs(harness: Harness) -> None:
    check_write_is_rejected_when_a_chunk_text_differs(harness)


def test_write_leaves_the_other_law_alone(harness: Harness) -> None:
    check_write_leaves_the_other_law_alone(harness)


def test_a_driver_error_after_the_vectors_keeps_the_previous_embeddings(
    conn: Connection, store: PostgresArticleEmbeddingStore
) -> None:
    seed_law(conn, LAW_A, chunks_of(LAW_A))
    store.write_embeddings(LAW_A, embedded(chunks_of(LAW_A)), make_state())
    before = stored_embeddings(conn, LAW_A)

    # 65 characters do not fit the char(64) column, so recording the state fails.
    with pytest.raises(StorageError) as excinfo:
        store.write_embeddings(LAW_A, embedded(chunks_of(LAW_A), first=10), make_state("b" * 65))

    assert str(excinfo.value) == (
        f"cannot write embeddings of law {LAW_A} (StringDataRightTruncation, sqlstate 22001)"
    )
    assert stored_embeddings(conn, LAW_A) == before
    assert store.stored_embedding_state(LAW_A) == make_state()


def test_deleting_the_law_removes_its_embedding_state(
    conn: Connection, store: PostgresArticleEmbeddingStore
) -> None:
    seed_law(conn, LAW_A, chunks_of(LAW_A))
    store.write_embeddings(LAW_A, embedded(chunks_of(LAW_A)), make_state())

    conn.execute(_DELETE_LAW, (LAW_A,))

    assert conn.execute(_COUNT_SETS).fetchone() == (0,)


def test_ingested_at_is_set_and_moves_forward_on_a_new_write(
    conn: Connection, store: PostgresArticleEmbeddingStore
) -> None:
    seed_law(conn, LAW_A, chunks_of(LAW_A))

    store.write_embeddings(LAW_A, embedded(chunks_of(LAW_A)), make_state())
    first = conn.execute(_INGESTED_AT, (LAW_A,)).fetchone()
    store.write_embeddings(LAW_A, embedded(chunks_of(LAW_A)), make_state("b" * 64))
    second = conn.execute(_INGESTED_AT, (LAW_A,)).fetchone()

    assert first is not None and second is not None
    assert cast(datetime, second[0]) > cast(datetime, first[0])
