"""``exegesis ingest --chunking fixed`` against a real PostgreSQL test database.

The helpers come from tests/integration/test_postgres_store.py so that the sample law
and the ingest command call stay defined once; this file is tied to that module.

The article path runs first because ``chunks_fixed_sets`` has a foreign key to
``laws``. The two writes are separate transactions, so a failure in the fixed one
leaves the article chunks in place.
"""

import logging
import re
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest
from integration.db_guard import SecretUrl
from integration.test_postgres_store import (
    LAW_NO,
    LAW_TEXT,
    assert_no_leak,
    chunk_rows,
    law_row,
    write_law,
    write_manifest,
)

from exegesis import cli

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

# Three articles of about 700 characters: one fixed window holds about 1000.
LONG_TEXT = "ÖRNEK KANUN\n" + "\n".join(
    f"Madde {n} - " + " ".join(["kelime"] * 100) for n in (1, 2, 3)
)

_FIXED_ROWS = "SELECT id, sira, madde_nolar FROM chunks_fixed ORDER BY id"
_FIXED_STATE = """
SELECT chunk_set_hash, chunk_size, chunk_overlap, embedding_model, embedding_revision, ingested_at
FROM chunks_fixed_sets WHERE kanun_no = %s
"""
_DROP_TEST_INDEX = "DROP INDEX IF EXISTS test_one_fixed_chunk_per_law"
_CREATE_TEST_INDEX = "CREATE UNIQUE INDEX test_one_fixed_chunk_per_law ON chunks_fixed (kanun_no)"
_TEST_INDEX_EXISTS = "SELECT 1 FROM pg_indexes WHERE indexname = 'test_one_fixed_chunk_per_law'"

ARTICLE_LINE = re.compile(rf"law={LAW_NO} articles=3 chunks=3 status=(\w+)")
FIXED_LINE = re.compile(rf"law={LAW_NO} fixed_chunks=(\d+) status=(\w+)")


def run_ingest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: SecretUrl,
    text: str,
    *options: str,
) -> int:
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, test_database_url.reveal())
    manifest = write_manifest(tmp_path, write_law(tmp_path, text))
    return cli.main(["ingest", "--manifest", str(manifest), "--raw-dir", str(tmp_path), *options])


def fixed_rows(conn: Connection) -> list[tuple[object, ...]]:
    return conn.execute(_FIXED_ROWS).fetchall()


def fixed_state(conn: Connection) -> tuple[object, ...] | None:
    return conn.execute(_FIXED_STATE, (LAW_NO,)).fetchone()


@pytest.fixture
def one_fixed_chunk_per_law(conn: Connection) -> Iterator[None]:
    """A temporary extra unique index: a law may have only one fixed chunk."""
    conn.execute(_DROP_TEST_INDEX)
    conn.execute(_CREATE_TEST_INDEX)
    yield
    conn.execute(_DROP_TEST_INDEX)
    assert conn.execute(_TEST_INDEX_EXISTS).fetchone() is None


def test_fixed_chunking_also_writes_article_chunks(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    test_database_url: SecretUrl,
) -> None:
    caplog.set_level(logging.INFO)

    code = run_ingest(tmp_path, monkeypatch, test_database_url, LAW_TEXT, "--chunking", "fixed")

    assert code == cli.EXIT_OK
    assert len(chunk_rows(conn)) == 3
    assert len(fixed_rows(conn)) >= 1
    assert fixed_state(conn) is not None
    assert "total laws=1 articles=3 chunks=3" in caplog.text
    assert re.search(r"total fixed_chunks=\d+", caplog.text)


def test_article_chunking_is_the_default_and_unchanged(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    test_database_url: SecretUrl,
) -> None:
    caplog.set_level(logging.INFO)

    code = run_ingest(tmp_path, monkeypatch, test_database_url, LAW_TEXT)

    assert code == cli.EXIT_OK
    assert len(chunk_rows(conn)) == 3
    assert fixed_rows(conn) == [] and fixed_state(conn) is None
    assert "total laws=1 articles=3 chunks=3" in caplog.text
    assert "fixed_chunks" not in caplog.text


def test_fixed_chunking_after_article_run_adds_only_fixed_chunks(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: SecretUrl,
) -> None:
    assert run_ingest(tmp_path, monkeypatch, test_database_url, LAW_TEXT) == cli.EXIT_OK
    chunks_before, law_before = chunk_rows(conn), law_row(conn)
    assert fixed_rows(conn) == []

    code = run_ingest(tmp_path, monkeypatch, test_database_url, LAW_TEXT, "--chunking", "fixed")

    assert code == cli.EXIT_OK
    assert chunk_rows(conn) == chunks_before
    assert law_row(conn) == law_before
    assert len(fixed_rows(conn)) >= 1 and fixed_state(conn) is not None


def test_second_fixed_run_skips_both_paths(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    test_database_url: SecretUrl,
) -> None:
    caplog.set_level(logging.INFO)
    options = ("--chunking", "fixed")
    assert run_ingest(tmp_path, monkeypatch, test_database_url, LAW_TEXT, *options) == cli.EXIT_OK
    article_before, law_before = chunk_rows(conn), law_row(conn)
    fixed_before, state_before = fixed_rows(conn), fixed_state(conn)
    caplog.clear()

    assert run_ingest(tmp_path, monkeypatch, test_database_url, LAW_TEXT, *options) == cli.EXIT_OK

    article_line, fixed_line = ARTICLE_LINE.search(caplog.text), FIXED_LINE.search(caplog.text)
    assert article_line is not None and article_line.group(1) == "skipped"
    assert fixed_line is not None and fixed_line.group(2) == "skipped"
    # laws.ingested_at moves only on a write or a real metadata change (postgres.py).
    assert chunk_rows(conn) == article_before and law_row(conn) == law_before
    assert fixed_rows(conn) == fixed_before and fixed_state(conn) == state_before


def test_fixed_failure_keeps_the_article_chunks_and_exits_3(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
    test_database_url: SecretUrl,
    one_fixed_chunk_per_law: None,
) -> None:
    caplog.set_level(logging.INFO)

    code = run_ingest(tmp_path, monkeypatch, test_database_url, LONG_TEXT, "--chunking", "fixed")

    assert code == cli.EXIT_STORAGE_ERROR
    expected = f"error: cannot write fixed chunks of law {LAW_NO} (UniqueViolation, sqlstate 23505)"
    assert expected in caplog.text
    output = caplog.text + capsys.readouterr().err
    for server_text in ("duplicate key", "Key (", "test_one_fixed_chunk_per_law"):
        assert server_text not in output
    assert_no_leak(output, tmp_path, test_database_url)
    # The article chunks were committed earlier; the fixed write rolled back.
    assert len(chunk_rows(conn)) == 3
    assert fixed_rows(conn) == [] and fixed_state(conn) is None


def test_rerun_after_a_fixed_failure_completes_the_fixed_chunks(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    test_database_url: SecretUrl,
    one_fixed_chunk_per_law: None,
) -> None:
    caplog.set_level(logging.INFO)
    options = ("--chunking", "fixed")
    first = run_ingest(tmp_path, monkeypatch, test_database_url, LONG_TEXT, *options)
    assert first == cli.EXIT_STORAGE_ERROR
    conn.execute(_DROP_TEST_INDEX)
    caplog.clear()

    code = run_ingest(tmp_path, monkeypatch, test_database_url, LONG_TEXT, *options)

    assert code == cli.EXIT_OK
    article_line, fixed_line = ARTICLE_LINE.search(caplog.text), FIXED_LINE.search(caplog.text)
    assert article_line is not None and article_line.group(1) == "skipped"
    assert fixed_line is not None and fixed_line.group(2) == "written"
    assert len(fixed_rows(conn)) > 1 and fixed_state(conn) is not None
