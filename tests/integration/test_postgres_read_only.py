"""The read-only connection the eval command reads through, on a real PostgreSQL."""

import os
from collections.abc import Iterator
from uuid import uuid4

import psycopg
import pytest
from fixed_store_contract import chunks_of, embedded, make_state, one_hot
from integration.db_guard import INGEST_DATABASE_VARIABLE, SecretUrl, check_test_database
from integration.law_rows import add_law
from psycopg import sql
from psycopg.conninfo import make_conninfo
from search_contract import IDENTITY, LAW_A

from exegesis.infrastructure.postgres import (
    PgVectorSearch,
    PostgresFixedChunkStore,
    apply_schema,
    connect,
)
from exegesis.ingestion.ports import StorageError

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

_SHOW_READ_ONLY = "SHOW transaction_read_only"
_SNAPSHOT = """
SELECT (SELECT count(*) FROM laws), (SELECT count(*) FROM chunks),
       (SELECT count(*) FROM chunks_fixed), (SELECT count(*) FROM chunks_fixed_sets),
       (SELECT max(ingested_at) FROM laws), (SELECT max(ingested_at) FROM chunks_fixed_sets)
"""
_PUBLIC_TABLES = "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'"
_VECTOR_EXTENSIONS = "SELECT count(*) FROM pg_extension WHERE extname = 'vector'"


@pytest.fixture
def read_only(test_database_url: SecretUrl) -> Iterator[Connection]:
    with connect(test_database_url.reveal(), read_only=True) as connection:
        yield connection


@pytest.fixture
def empty_database(conn: Connection, test_database_url: SecretUrl) -> Iterator[SecretUrl]:
    """A new database without any table, dropped afterwards; the shared one is left alone."""
    name = f"exegesis_empty_{uuid4().hex[:8]}_test"
    url = check_test_database(
        make_conninfo(test_database_url.reveal(), dbname=name),
        os.environ.get(INGEST_DATABASE_VARIABLE),
    )
    refused = False
    try:
        conn.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    except psycopg.errors.InsufficientPrivilege:
        refused = True
    if refused:
        pytest.fail("the test role may not create a database", pytrace=False)
    try:
        yield url
    finally:
        conn.execute(sql.SQL("DROP DATABASE {} WITH (FORCE)").format(sql.Identifier(name)))


def _one_row(connection: Connection, query: str) -> tuple[object, ...]:
    row = connection.execute(query).fetchone()
    assert row is not None
    return row


def test_read_only_connection_reports_read_only(read_only: Connection) -> None:
    assert _one_row(read_only, _SHOW_READ_ONLY) == ("on",)


def test_default_connection_stays_writable(test_database_url: SecretUrl) -> None:
    with connect(test_database_url.reveal()) as connection:
        assert _one_row(connection, _SHOW_READ_ONLY) == ("off",)


def test_read_only_connection_rejects_a_write(conn: Connection, read_only: Connection) -> None:
    # A read first: the setting has to hold beyond the first transaction of the session.
    before = _one_row(read_only, _SNAPSHOT)

    with pytest.raises(psycopg.errors.ReadOnlySqlTransaction) as caught:
        add_law(read_only, LAW_A)

    assert caught.value.sqlstate == "25006"
    assert _one_row(conn, _SNAPSHOT) == before


def test_fixed_store_write_fails_on_a_read_only_connection(
    conn: Connection, read_only: Connection
) -> None:
    add_law(conn, LAW_A)
    state = make_state(model=IDENTITY.model, revision=IDENTITY.revision)

    with pytest.raises(StorageError) as caught:
        PostgresFixedChunkStore(read_only).replace_fixed_chunks(
            LAW_A, embedded(chunks_of(LAW_A)), state
        )

    assert "sqlstate 25006" in str(caught.value)


def test_schema_cannot_be_applied_on_a_read_only_connection(read_only: Connection) -> None:
    with pytest.raises(StorageError) as caught:
        apply_schema(read_only)

    assert "sqlstate 25006" in str(caught.value)


def test_missing_fixed_tables_give_storage_error_and_stay_missing(
    empty_database: SecretUrl,
) -> None:
    with connect(empty_database.reveal(), read_only=True) as connection:
        with pytest.raises(StorageError) as caught:
            PgVectorSearch(connection).stored_identities()

    assert str(caught.value) == (
        "cannot read the index identities (UndefinedTable, sqlstate 42P01)"
    )
    with connect(empty_database.reveal()) as connection:
        assert _one_row(connection, _PUBLIC_TABLES) == (0,)
        assert _one_row(connection, _VECTOR_EXTENSIONS) == (0,)


def test_reading_through_a_read_only_connection_changes_nothing(
    conn: Connection, read_only: Connection
) -> None:
    add_law(conn, LAW_A)
    chunks = chunks_of(LAW_A)
    state = make_state(model=IDENTITY.model, revision=IDENTITY.revision)
    PostgresFixedChunkStore(conn).replace_fixed_chunks(LAW_A, embedded(chunks), state)
    before = _one_row(conn, _SNAPSHOT)
    search = PgVectorSearch(read_only)

    identities = search.stored_identities()
    found = search.nearest(one_hot(1), 1)

    assert identities == {IDENTITY}
    assert [chunk.sira for chunk in found] == [chunks[1].sira]
    assert _one_row(conn, _SNAPSHOT) == before
