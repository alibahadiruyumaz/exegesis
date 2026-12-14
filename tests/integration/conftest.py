"""Fixtures for integration tests: a guarded connection to the test database.

The connection is made only from the URL the guard returns, the server must
confirm a database name ending in "_test", and every test starts from empty
tables (TRUNCATE on that connection only). Problems end the run with a plain
message (pytest.fail, pytrace=False): never skipped, never a traceback.
"""

import os
from collections.abc import Iterator
from uuid import uuid4

import psycopg
import pytest
from integration.db_guard import (
    INGEST_DATABASE_VARIABLE,
    TEST_DATABASE_VARIABLE,
    SecretUrl,
    UnsafeTestDatabase,
    check_test_database,
)
from psycopg import sql
from psycopg.conninfo import make_conninfo

from exegesis.infrastructure.postgres import apply_schema, connect
from exegesis.ingestion.ports import StorageError

_CURRENT_DATABASE = "SELECT current_database()"
_TRUNCATE = (
    "TRUNCATE laws, chunks, chunks_sets, chunks_fixed, chunks_fixed_sets RESTART IDENTITY CASCADE"
)


# pytest.fail is always called outside the except block, so no earlier
# exception is chained into the report: only the one-line message is shown.


@pytest.fixture(scope="session")
def test_database_url() -> SecretUrl:
    try:
        return check_test_database(
            os.environ.get(TEST_DATABASE_VARIABLE), os.environ.get(INGEST_DATABASE_VARIABLE)
        )
    except UnsafeTestDatabase as error:
        message = str(error)
    pytest.fail(message, pytrace=False)


def _open(url: SecretUrl) -> psycopg.Connection[tuple[object, ...]]:
    try:
        return connect(url.reveal())
    except StorageError as error:
        message = f"test database: {error}"
    pytest.fail(message, pytrace=False)


def _prepare(connection: psycopg.Connection[tuple[object, ...]]) -> None:
    row = connection.execute(_CURRENT_DATABASE).fetchone()
    if row is None or not str(row[0]).endswith("_test"):
        pytest.fail("connected database name does not end with _test", pytrace=False)
    try:
        apply_schema(connection)
        return
    except StorageError as error:
        message = f"test database: {error}"
    pytest.fail(message, pytrace=False)


@pytest.fixture(scope="session")
def conn(test_database_url: SecretUrl) -> Iterator[psycopg.Connection[tuple[object, ...]]]:
    with _open(test_database_url) as connection:
        _prepare(connection)
        yield connection


@pytest.fixture
def empty_database(
    conn: psycopg.Connection[tuple[object, ...]], test_database_url: SecretUrl
) -> Iterator[SecretUrl]:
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


@pytest.fixture(autouse=True)
def clean(conn: psycopg.Connection[tuple[object, ...]]) -> None:
    conn.execute(_TRUNCATE)
