"""Fixed-size chunk storage against a real PostgreSQL test database.

Shared expectations (tests/fixed_store_contract.py) run against
``PostgresFixedChunkStore``; the tests below are about PostgreSQL itself: the
schema, the foreign key, transactions and ``ingested_at``.
"""

from collections.abc import Sequence
from dataclasses import replace
from datetime import date, datetime
from pathlib import Path
from typing import cast

import psycopg
import pytest
from fixed_store_contract import (
    HASH,
    LAW_A,
    Harness,
    StoredChunk,
    check_a_chunk_touching_no_article_keeps_an_empty_article_list,
    check_embedding_identity_is_reported_when_both_parts_are_set,
    check_embeddings_are_stored_with_their_chunks,
    check_half_filled_embedding_identity_is_rejected,
    check_replace_keeps_chunks_in_order_with_their_articles,
    check_replace_removes_the_previous_chunks_of_that_law_only,
    check_replace_with_no_chunks_still_stores_the_state,
    check_replace_without_an_embedding_identity_is_rejected,
    check_returns_nothing_for_a_law_never_stored,
    check_state_is_reported_after_replace,
    chunks_of,
    embedded,
    make_state,
)

from exegesis.infrastructure.postgres import PostgresChunkStore, PostgresFixedChunkStore
from exegesis.ingestion.models import LawSource
from exegesis.ingestion.normalize import normalize_text, text_hash
from exegesis.ingestion.ports import StorageError
from exegesis.ingestion.service import ingest_law

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

_INSERT_LAW = """
INSERT INTO laws (kanun_no, kanun_adi, resmi_gazete_tarihi, kaynak_tarihi,
                  text_sha256, chunk_set_hash, chunk_char_limit)
VALUES (%s, %s, %s, %s, %s, %s, %s)
"""
_CHUNK_ROWS = """
SELECT sira, baslangic, bitis, metin, metin_hash, madde_nolar
FROM chunks_fixed WHERE kanun_no = %s ORDER BY sira
"""
_EMBEDDING_ROWS = "SELECT embedding::text FROM chunks_fixed WHERE kanun_no = %s ORDER BY sira"
_COUNT_CHUNKS = "SELECT count(*) FROM chunks_fixed"
_COUNT_SETS = "SELECT count(*) FROM chunks_fixed_sets"
_TABLES = "SELECT to_regclass('chunks_fixed'), to_regclass('chunks_fixed_sets')"
_INGESTED_AT = "SELECT ingested_at FROM chunks_fixed_sets WHERE kanun_no = %s"
_DELETE_LAW = "DELETE FROM laws WHERE kanun_no = %s"


LAW_TEXT = """ÖRNEK KANUN
Amaç
Madde 1 - Bu uydurma kanun mor kitapların raf düzenini anlatır.
"""


def write_law(raw_dir: Path) -> LawSource:
    # A small copy of the helper in test_postgres_store.py: no test module is imported.
    (raw_dir / f"{LAW_A}.txt").write_text(LAW_TEXT, encoding="utf-8")
    return LawSource(
        kanun_no=LAW_A,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
        kaynak_tarihi=date(2026, 12, 2),
        text_sha256=text_hash(normalize_text(LAW_TEXT)),
    )


def stored_chunks(conn: Connection, kanun_no: int) -> list[StoredChunk]:
    rows = conn.execute(_CHUNK_ROWS, (kanun_no,)).fetchall()
    return [cast(StoredChunk, (*row[:5], tuple(cast(Sequence[str], row[5])))) for row in rows]


def stored_embeddings(conn: Connection, kanun_no: int) -> list[tuple[float, ...]]:
    """The vectors as PostgreSQL holds them (pgvector prints ``[1,0,...]``)."""
    rows = conn.execute(_EMBEDDING_ROWS, (kanun_no,)).fetchall()
    return [tuple(float(x) for x in str(row[0]).strip("[]").split(",")) for row in rows]


def add_law(conn: Connection, kanun_no: int) -> None:
    conn.execute(
        _INSERT_LAW,
        (kanun_no, "Örnek Kütüphane Kanunu", date(2000, 1, 1), date(2026, 12, 2), HASH, HASH, 1500),
    )


@pytest.fixture
def store(conn: Connection) -> PostgresFixedChunkStore:
    return PostgresFixedChunkStore(conn)


@pytest.fixture
def harness(conn: Connection, store: PostgresFixedChunkStore) -> Harness:
    return Harness(
        store=store,
        add_law=lambda kanun_no: add_law(conn, kanun_no),
        chunks=lambda kanun_no: stored_chunks(conn, kanun_no),
        embeddings=lambda kanun_no: stored_embeddings(conn, kanun_no),
    )


def test_returns_nothing_for_a_law_never_stored(harness: Harness) -> None:
    check_returns_nothing_for_a_law_never_stored(harness)


def test_state_is_reported_after_replace(harness: Harness) -> None:
    check_state_is_reported_after_replace(harness)


def test_embedding_identity_is_reported_when_both_parts_are_set(harness: Harness) -> None:
    check_embedding_identity_is_reported_when_both_parts_are_set(harness)


def test_half_filled_embedding_identity_is_rejected(harness: Harness) -> None:
    check_half_filled_embedding_identity_is_rejected(harness)


def test_replace_without_an_embedding_identity_is_rejected(harness: Harness) -> None:
    check_replace_without_an_embedding_identity_is_rejected(harness)


def test_embeddings_are_stored_with_their_chunks(harness: Harness) -> None:
    check_embeddings_are_stored_with_their_chunks(harness)


def test_replace_keeps_chunks_in_order_with_their_articles(harness: Harness) -> None:
    check_replace_keeps_chunks_in_order_with_their_articles(harness)


def test_replace_removes_the_previous_chunks_of_that_law_only(harness: Harness) -> None:
    check_replace_removes_the_previous_chunks_of_that_law_only(harness)


def test_replace_with_no_chunks_still_stores_the_state(harness: Harness) -> None:
    check_replace_with_no_chunks_still_stores_the_state(harness)


def test_a_chunk_touching_no_article_keeps_an_empty_article_list(harness: Harness) -> None:
    check_a_chunk_touching_no_article_keeps_an_empty_article_list(harness)


def test_schema_adds_two_empty_tables(conn: Connection) -> None:
    tables = conn.execute(_TABLES).fetchone()
    assert tables is not None and None not in tables

    assert conn.execute(_COUNT_CHUNKS).fetchone() == (0,)
    assert conn.execute(_COUNT_SETS).fetchone() == (0,)


def test_replace_for_a_law_that_was_never_stored_fails_with_storage_error(
    store: PostgresFixedChunkStore,
) -> None:
    with pytest.raises(StorageError):
        store.replace_fixed_chunks(LAW_A, embedded(chunks_of(LAW_A)), make_state())

    assert store.stored_fixed_state(LAW_A) is None


def test_deleting_the_law_removes_its_fixed_chunks_and_state(
    conn: Connection, store: PostgresFixedChunkStore
) -> None:
    add_law(conn, LAW_A)
    store.replace_fixed_chunks(LAW_A, embedded(chunks_of(LAW_A)), make_state())

    conn.execute(_DELETE_LAW, (LAW_A,))

    assert conn.execute(_COUNT_CHUNKS).fetchone() == (0,)
    assert conn.execute(_COUNT_SETS).fetchone() == (0,)


def test_a_failed_replace_keeps_the_previous_state(
    conn: Connection, store: PostgresFixedChunkStore
) -> None:
    add_law(conn, LAW_A)
    chunks = chunks_of(LAW_A)
    store.replace_fixed_chunks(LAW_A, embedded(chunks), make_state())
    before = stored_chunks(conn, LAW_A)
    same_position = [replace(chunk, sira=0) for chunk in chunks[:2]]

    with pytest.raises(StorageError):
        store.replace_fixed_chunks(LAW_A, embedded(same_position), make_state("b" * 64))

    assert stored_chunks(conn, LAW_A) == before
    assert store.stored_fixed_state(LAW_A) == make_state()


def test_ingested_at_is_set_and_moves_forward_on_replace(
    conn: Connection, store: PostgresFixedChunkStore
) -> None:
    add_law(conn, LAW_A)

    store.replace_fixed_chunks(LAW_A, embedded(chunks_of(LAW_A)), make_state())
    first = conn.execute(_INGESTED_AT, (LAW_A,)).fetchone()
    store.replace_fixed_chunks(LAW_A, embedded(chunks_of(LAW_A)), make_state("b" * 64))
    second = conn.execute(_INGESTED_AT, (LAW_A,)).fetchone()

    assert first is not None and second is not None
    assert cast(datetime, second[0]) > cast(datetime, first[0])


def test_article_ingest_leaves_the_fixed_tables_empty(conn: Connection, tmp_path: Path) -> None:
    source = write_law(tmp_path)

    ingest_law(source, tmp_path, PostgresChunkStore(conn))

    assert conn.execute(_COUNT_CHUNKS).fetchone() == (0,)
    assert conn.execute(_COUNT_SETS).fetchone() == (0,)
