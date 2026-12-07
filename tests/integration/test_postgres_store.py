"""Ingestion against a real PostgreSQL test database (fixtures in conftest.py).

The law text is invented: three articles, the second one long enough to be
split into paragraphs when the chunk limit is 200 characters.
"""

import json
import logging
import traceback
from collections.abc import Iterator
from dataclasses import replace
from datetime import date, datetime
from pathlib import Path

import psycopg
import pytest
from integration.db_guard import SecretUrl
from psycopg.conninfo import conninfo_to_dict

from exegesis import cli
from exegesis.infrastructure.postgres import PostgresChunkStore, apply_schema
from exegesis.ingestion.chunker import CHUNK_CHAR_LIMIT, chunk_law, chunk_set_hash
from exegesis.ingestion.models import LawSource
from exegesis.ingestion.normalize import normalize_text, text_hash
from exegesis.ingestion.parser import parse_articles
from exegesis.ingestion.ports import StorageError
from exegesis.ingestion.service import IngestStatus, ingest_law

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

LAW_NO = 9999
LAW_TEXT = """ÖRNEK KANUN
Amaç
Madde 1 - Bu uydurma kanun mor kitapların raf düzenini anlatır.
Raflar
Madde 2 - (1) Raf görevlisi her salı sabahı mor kitapları sayar ve sonucu mavi deftere yazar.
(2) Sayımda eksik çıkan kitaplar için kütüphane müdürüne aynı gün içinde yazılı bildirim yapılır.
(3) Fazla çıkan kitaplar ayrı bir sepete konur ve sahibi bulunana kadar bu sepette bekletilir.
Kapsam
Madde 3 - Bu kanun bütün raflara uygulanır.
"""
SPLIT_LIMIT = 200

_CHUNK_ROWS = "SELECT id, madde_no, fikra_no, metin FROM chunks ORDER BY id"
_LAW_ROW = """
SELECT kanun_adi, kaynak_tarihi, text_sha256, chunk_set_hash, chunk_char_limit, ingested_at
FROM laws WHERE kanun_no = %s
"""
_DROP_TEST_INDEX = "DROP INDEX IF EXISTS test_one_chunk_per_law"
_CREATE_TEST_INDEX = "CREATE UNIQUE INDEX test_one_chunk_per_law ON chunks (kanun_no)"
_TEST_INDEX_EXISTS = "SELECT 1 FROM pg_indexes WHERE indexname = 'test_one_chunk_per_law'"


def write_law(raw_dir: Path, text: str = LAW_TEXT) -> LawSource:
    (raw_dir / f"{LAW_NO}.txt").write_text(text, encoding="utf-8")
    return LawSource(
        kanun_no=LAW_NO,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
        kaynak_tarihi=date(2026, 12, 2),
        text_sha256=text_hash(normalize_text(text)),
    )


def write_manifest(directory: Path, source: LawSource) -> Path:
    entry = {
        "kanun_no": source.kanun_no,
        "kanun_adi": source.kanun_adi,
        "resmi_gazete_tarihi": source.resmi_gazete_tarihi.isoformat(),
        "indirme_tarihi": source.kaynak_tarihi.isoformat(),
        "text_sha256": source.text_sha256,
    }
    path = directory / "sources.json"
    path.write_text(json.dumps({"sources": [entry]}), encoding="utf-8")
    return path


def chunk_rows(conn: Connection) -> list[tuple[object, ...]]:
    return conn.execute(_CHUNK_ROWS).fetchall()


def law_row(conn: Connection) -> tuple[object, ...] | None:
    return conn.execute(_LAW_ROW, (LAW_NO,)).fetchone()


def run_ingest_command(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: SecretUrl,
    text: str = LAW_TEXT,
) -> int:
    # The command reads EXEGESIS_DATABASE_URL; point it at the guarded test database.
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, test_database_url.reveal())
    manifest = write_manifest(tmp_path, write_law(tmp_path, text))
    return cli.main(["ingest", "--manifest", str(manifest), "--raw-dir", str(tmp_path)])


def assert_no_leak(output: str, tmp_path: Path, test_database_url: SecretUrl) -> None:
    """The command's output names no URL, password, file path or traceback."""
    assert "Traceback" not in output
    assert test_database_url.reveal() not in output
    assert "postgresql://" not in output
    assert str(tmp_path) not in output
    password = conninfo_to_dict(test_database_url.reveal()).get("password")
    if password:
        assert str(password) not in output


@pytest.fixture
def one_chunk_per_law(conn: Connection) -> Iterator[None]:
    """A temporary extra unique index: a law may have only one chunk."""
    conn.execute(_DROP_TEST_INDEX)
    conn.execute(_CREATE_TEST_INDEX)
    yield
    conn.execute(_DROP_TEST_INDEX)
    assert conn.execute(_TEST_INDEX_EXISTS).fetchone() is None


def test_applies_schema_twice_without_error(conn: Connection) -> None:
    apply_schema(conn)
    apply_schema(conn)

    row = conn.execute("SELECT to_regclass('laws'), to_regclass('chunks')").fetchone()
    assert row is not None and None not in row


def test_creates_vector_extension_when_schema_is_applied(conn: Connection) -> None:
    row = conn.execute("SELECT 1 FROM pg_extension WHERE extname = 'vector'").fetchone()
    assert row == (1,)


def test_writes_all_chunks_when_database_is_empty(conn: Connection, tmp_path: Path) -> None:
    source = write_law(tmp_path)

    result = ingest_law(source, tmp_path, PostgresChunkStore(conn))

    assert result.status is IngestStatus.WRITTEN
    assert (result.articles, result.chunks) == (3, 3)
    assert [(row[1], row[2]) for row in chunk_rows(conn)] == [("1", None), ("2", None), ("3", None)]
    law = law_row(conn)
    assert law is not None
    assert law[:3] == ("Örnek Kütüphane Kanunu", date(2026, 12, 2), source.text_sha256)
    assert law[4] == CHUNK_CHAR_LIMIT


def test_ingests_all_laws_when_database_is_empty(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    test_database_url: SecretUrl,
) -> None:
    caplog.set_level(logging.INFO)

    assert run_ingest_command(tmp_path, monkeypatch, test_database_url) == cli.EXIT_OK
    assert f"law={LAW_NO} articles=3 chunks=3 status=written" in caplog.text
    assert "total laws=1 articles=3 chunks=3" in caplog.text
    assert len(chunk_rows(conn)) == 3


def test_skips_all_laws_on_second_run(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    test_database_url: SecretUrl,
) -> None:
    caplog.set_level(logging.INFO)
    assert run_ingest_command(tmp_path, monkeypatch, test_database_url) == cli.EXIT_OK
    chunks_before, law_before = chunk_rows(conn), law_row(conn)
    caplog.clear()

    assert run_ingest_command(tmp_path, monkeypatch, test_database_url) == cli.EXIT_OK
    assert f"law={LAW_NO} articles=3 chunks=3 status=skipped" in caplog.text
    assert chunk_rows(conn) == chunks_before
    assert law_row(conn) == law_before


def test_exits_with_data_error_when_article_key_repeats(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
    test_database_url: SecretUrl,
) -> None:
    caplog.set_level(logging.INFO)
    broken = LAW_TEXT + "Madde 3 - Bu madde ikinci kez yazılmıştır.\n"

    code = run_ingest_command(tmp_path, monkeypatch, test_database_url, broken)

    assert code == cli.EXIT_DATA_ERROR
    assert "error: duplicate article key: 3" in caplog.text
    assert_no_leak(caplog.text + capsys.readouterr().err, tmp_path, test_database_url)
    assert law_row(conn) is None and chunk_rows(conn) == []


@pytest.mark.usefixtures("one_chunk_per_law")
def test_exits_with_storage_error_when_write_breaks_a_unique_index(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
    test_database_url: SecretUrl,
) -> None:
    caplog.set_level(logging.INFO)

    code = run_ingest_command(tmp_path, monkeypatch, test_database_url)

    assert code == cli.EXIT_STORAGE_ERROR
    assert f"error: cannot write law {LAW_NO} (UniqueViolation, sqlstate 23505)" in caplog.text
    output = caplog.text + capsys.readouterr().err
    for server_text in ("duplicate key", "Key (", "test_one_chunk_per_law"):
        assert server_text not in output
    assert_no_leak(output, tmp_path, test_database_url)
    # The write ran in one transaction and was rolled back.
    assert law_row(conn) is None and chunk_rows(conn) == []


def test_updates_law_metadata_when_text_and_chunks_unchanged(
    conn: Connection, tmp_path: Path
) -> None:
    store = PostgresChunkStore(conn)
    source = write_law(tmp_path)
    ingest_law(source, tmp_path, store)
    chunks_before, law_before = chunk_rows(conn), law_row(conn)

    renamed = replace(source, kanun_adi="Yeni Örnek Kanun", kaynak_tarihi=date(2026, 12, 4))
    result = ingest_law(renamed, tmp_path, store)

    assert result.status is IngestStatus.METADATA_UPDATED
    law = law_row(conn)
    assert law is not None and law[:2] == ("Yeni Örnek Kanun", date(2026, 12, 4))
    assert chunk_rows(conn) == chunks_before
    # Hashes and chunk limit are untouched; the row itself was rewritten.
    assert law_before is not None and law[2:5] == law_before[2:5]
    assert isinstance(law[5], datetime) and isinstance(law_before[5], datetime)
    assert law[5] > law_before[5]


def test_updates_chunk_char_limit_when_chunks_unchanged(conn: Connection, tmp_path: Path) -> None:
    store = PostgresChunkStore(conn)
    source = write_law(tmp_path)
    ingest_law(source, tmp_path, store, chunk_char_limit=1500)
    chunks_before = chunk_rows(conn)

    result = ingest_law(source, tmp_path, store, chunk_char_limit=1400)

    assert result.status is IngestStatus.METADATA_UPDATED
    law = law_row(conn)
    assert law is not None and law[4] == 1400
    assert chunk_rows(conn) == chunks_before


def test_rewrites_chunks_when_text_unchanged_but_chunking_changes(
    conn: Connection, tmp_path: Path
) -> None:
    store = PostgresChunkStore(conn)
    source = write_law(tmp_path)
    ingest_law(source, tmp_path, store)
    law_before = law_row(conn)

    result = ingest_law(source, tmp_path, store, chunk_char_limit=SPLIT_LIMIT)

    assert result.status is IngestStatus.WRITTEN
    assert [(row[1], row[2]) for row in chunk_rows(conn)] == [
        ("1", None),
        ("2", 1),
        ("2", 2),
        ("2", 3),
        ("3", None),
    ]
    law_after = law_row(conn)
    assert law_before is not None and law_after is not None
    assert law_after[3] != law_before[3]
    assert law_after[4] == SPLIT_LIMIT


def test_replaces_law_chunks_when_text_hash_changes(conn: Connection, tmp_path: Path) -> None:
    store = PostgresChunkStore(conn)
    ingest_law(write_law(tmp_path), tmp_path, store)

    changed_text = LAW_TEXT.replace("bütün raflara", "yalnızca mor raflara")
    changed = write_law(tmp_path, changed_text)
    result = ingest_law(changed, tmp_path, store)

    assert result.status is IngestStatus.WRITTEN
    texts = {row[1]: row[3] for row in chunk_rows(conn)}
    assert texts["3"] == "Bu kanun yalnızca mor raflara uygulanır."
    law = law_row(conn)
    assert law is not None and law[2] == changed.text_sha256


def write_then_fail_rewrite(
    conn: Connection, tmp_path: Path
) -> tuple[list[tuple[object, ...]], tuple[object, ...] | None, StorageError]:
    """Write the law, then try a rewrite whose chunk list repeats one key.

    The rewrite upserts the law row and deletes the chunks before the second
    insert of the repeated key fails. Returns the rows from before the
    rewrite and the error it raised.
    """
    store = PostgresChunkStore(conn)
    source = write_law(tmp_path)
    ingest_law(source, tmp_path, store)
    chunks_before, law_before = chunk_rows(conn), law_row(conn)
    articles = parse_articles(
        LAW_TEXT,
        kanun_no=LAW_NO,
        kanun_adi=source.kanun_adi,
        resmi_gazete_tarihi=source.resmi_gazete_tarihi,
    )
    chunks = chunk_law(articles, SPLIT_LIMIT)
    duplicated = [*chunks, chunks[0]]
    with pytest.raises(StorageError) as excinfo:
        store.replace_law(source, duplicated, chunk_set_hash(duplicated), SPLIT_LIMIT)
    return chunks_before, law_before, excinfo.value


def test_keeps_old_chunks_when_replace_law_fails_midway(conn: Connection, tmp_path: Path) -> None:
    chunks_before, law_before, error = write_then_fail_rewrite(conn, tmp_path)

    assert str(error) == f"cannot write law {LAW_NO} (UniqueViolation, sqlstate 23505)"
    # The upsert and the delete were rolled back: same ids, same law row.
    assert chunk_rows(conn) == chunks_before
    assert law_row(conn) == law_before


def test_storage_error_hides_server_text_when_query_fails(conn: Connection, tmp_path: Path) -> None:
    _, _, error = write_then_fail_rewrite(conn, tmp_path)
    rendered = "".join(traceback.format_exception(error))

    expected = f"cannot write law {LAW_NO} (UniqueViolation, sqlstate 23505)"
    assert expected in str(error) and expected in rendered
    for server_text in ("duplicate key", "chunks_key", "already exists", "Key ("):
        assert server_text not in rendered
    assert error.__cause__ is None
    assert error.__suppress_context__


def test_stores_sql_metacharacters_verbatim_when_text_contains_quote_and_semicolon(
    conn: Connection, tmp_path: Path
) -> None:
    hostile = "Rafın adı 'mor'); DROP TABLE chunks; -- yazılır."
    text = LAW_TEXT.replace("Bu uydurma kanun mor kitapların raf düzenini anlatır.", hostile)

    ingest_law(write_law(tmp_path, text), tmp_path, PostgresChunkStore(conn))

    texts = {row[1]: row[3] for row in chunk_rows(conn)}
    assert texts["1"] == hostile
    row = conn.execute("SELECT to_regclass('chunks')").fetchone()
    assert row is not None and row[0] is not None
