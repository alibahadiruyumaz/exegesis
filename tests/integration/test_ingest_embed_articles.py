"""``exegesis ingest --embed-articles`` against a real PostgreSQL test database.

The article chunks are written first, then their embeddings, then (with
``--chunking fixed``) the fixed chunks. Each is its own transaction, so a failing
step leaves the earlier ones in place.
"""

import json
import logging
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import psycopg
import pytest
from embedder_doubles import FailingEmbedder
from fake_embedder import FakeEmbedder
from integration.db_guard import SecretUrl

from exegesis import cli
from exegesis.ingestion.normalize import normalize_text, text_hash
from exegesis.ingestion.ports import Embedder

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

LAW_NO = 9999
# Three articles of about 700 characters: one fixed window holds about 1000.
LAW_TEXT = "ÖRNEK KANUN\n" + "\n".join(
    f"Madde {n} - " + " ".join(["kelime"] * 100) for n in (1, 2, 3)
)
# The same articles with other words: a different chunk set.
OTHER_TEXT = LAW_TEXT.replace("kelime", "sözcük")

_EMBEDDED = "SELECT count(*), count(embedding) FROM chunks"
_STATE = """
SELECT embedding_model, embedding_revision, ingested_at FROM chunks_sets WHERE kanun_no = %s
"""
_SET_HASHES = """
SELECT s.chunk_set_hash, l.chunk_set_hash
FROM chunks_sets s JOIN laws l USING (kanun_no) WHERE kanun_no = %s
"""
_COUNT_FIXED = "SELECT count(*), count(embedding) FROM chunks_fixed"
_DROP_TEST_INDEX = "DROP INDEX IF EXISTS test_one_fixed_chunk_per_law"
_CREATE_TEST_INDEX = "CREATE UNIQUE INDEX test_one_fixed_chunk_per_law ON chunks_fixed (kanun_no)"


def run_ingest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: SecretUrl,
    *options: str,
    embedder: Embedder | None = None,
    text: str = LAW_TEXT,
) -> int:
    (tmp_path / f"{LAW_NO}.txt").write_text(text, encoding="utf-8")
    entry = {
        "kanun_no": LAW_NO,
        "kanun_adi": "Örnek Kütüphane Kanunu",
        "resmi_gazete_tarihi": date(2000, 1, 1).isoformat(),
        "indirme_tarihi": date(2026, 12, 2).isoformat(),
        "text_sha256": text_hash(normalize_text(text)),
    }
    manifest = tmp_path / "sources.json"
    manifest.write_text(json.dumps({"sources": [entry]}), encoding="utf-8")
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, test_database_url.reveal())
    return cli.main(
        ["ingest", "--manifest", str(manifest), "--raw-dir", str(tmp_path), *options],
        embedder=embedder,
    )


def article_counts(conn: Connection) -> tuple[object, ...] | None:
    """(article chunks, article chunks with an embedding)."""
    return conn.execute(_EMBEDDED).fetchone()


def state(conn: Connection) -> tuple[object, ...] | None:
    return conn.execute(_STATE, (LAW_NO,)).fetchone()


def set_hashes(conn: Connection) -> tuple[object, ...] | None:
    """(hash recorded for the embeddings, hash of the law's stored chunks)."""
    return conn.execute(_SET_HASHES, (LAW_NO,)).fetchone()


def fixed_counts(conn: Connection) -> tuple[object, ...] | None:
    return conn.execute(_COUNT_FIXED).fetchone()


@pytest.fixture
def one_fixed_chunk_per_law(conn: Connection) -> Iterator[None]:
    """A temporary extra unique index: a law may have only one fixed chunk."""
    conn.execute(_DROP_TEST_INDEX)
    conn.execute(_CREATE_TEST_INDEX)
    yield
    conn.execute(_DROP_TEST_INDEX)


def test_embed_articles_stores_an_embedding_for_every_article_chunk(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: SecretUrl,
) -> None:
    code = run_ingest(
        tmp_path, monkeypatch, test_database_url, "--embed-articles", embedder=FakeEmbedder()
    )

    assert code == cli.EXIT_OK
    assert article_counts(conn) == (3, 3)
    stored = state(conn)
    identity = FakeEmbedder().identity
    assert stored is not None and stored[:2] == (identity.model, identity.revision)
    assert fixed_counts(conn) == (0, 0)


def test_without_embed_articles_the_embedder_is_never_used(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: SecretUrl,
) -> None:
    code = run_ingest(tmp_path, monkeypatch, test_database_url, embedder=FailingEmbedder())

    assert code == cli.EXIT_OK
    assert article_counts(conn) == (3, 0)
    assert state(conn) is None


def test_second_embed_articles_run_skips_without_embedding(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    test_database_url: SecretUrl,
) -> None:
    caplog.set_level(logging.INFO)
    options = ("--embed-articles",)
    first = run_ingest(tmp_path, monkeypatch, test_database_url, *options, embedder=FakeEmbedder())
    assert first == cli.EXIT_OK
    before = state(conn)
    caplog.clear()

    code = run_ingest(
        tmp_path, monkeypatch, test_database_url, *options, embedder=FailingEmbedder()
    )

    assert code == cli.EXIT_OK
    assert f"law={LAW_NO} embedded_chunks=3 status=skipped" in caplog.text
    assert article_counts(conn) == (3, 3)
    assert state(conn) == before


def test_chunks_rewritten_back_to_the_embedded_set_are_embedded_again(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: SecretUrl,
) -> None:
    def ingest(text: str, *options: str) -> int:
        return run_ingest(
            tmp_path,
            monkeypatch,
            test_database_url,
            *options,
            embedder=FakeEmbedder(),
            text=text,
        )

    assert ingest(LAW_TEXT, "--embed-articles") == cli.EXIT_OK
    embedded = set_hashes(conn)
    assert embedded is not None and embedded[0] == embedded[1]
    assert ingest(OTHER_TEXT) == cli.EXIT_OK
    rewritten = set_hashes(conn)
    assert rewritten is not None and rewritten[1] != embedded[1]

    assert ingest(LAW_TEXT) == cli.EXIT_OK
    # The record matches the chunks again, but they have no embedding.
    assert set_hashes(conn) == embedded
    assert article_counts(conn) == (3, 0)

    assert ingest(LAW_TEXT, "--embed-articles") == cli.EXIT_OK
    assert article_counts(conn) == (3, 3)


def test_article_embedding_failure_exits_4_and_keeps_the_article_chunks(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    test_database_url: SecretUrl,
) -> None:
    caplog.set_level(logging.INFO)

    code = run_ingest(
        tmp_path,
        monkeypatch,
        test_database_url,
        "--embed-articles",
        "--chunking",
        "fixed",
        embedder=FailingEmbedder(),
    )

    assert code == cli.EXIT_EMBEDDING_ERROR
    assert "error: the embedder is not available" in caplog.text
    assert article_counts(conn) == (3, 0)
    assert state(conn) is None
    assert fixed_counts(conn) == (0, 0)


def test_embed_articles_with_fixed_chunking_writes_all_three_with_one_embedder(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: SecretUrl,
) -> None:
    # A second build of the local embedder would raise StopIteration.
    only_one = iter([FakeEmbedder()])
    monkeypatch.setattr(cli, "_local_embedder", lambda: next(only_one))

    code = run_ingest(
        tmp_path, monkeypatch, test_database_url, "--embed-articles", "--chunking", "fixed"
    )

    assert code == cli.EXIT_OK
    assert article_counts(conn) == (3, 3)
    assert state(conn) is not None
    fixed = fixed_counts(conn)
    assert fixed is not None and fixed[0] == fixed[1] != 0


def test_fixed_failure_keeps_the_article_chunks_and_their_embeddings(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: SecretUrl,
    one_fixed_chunk_per_law: None,
) -> None:
    code = run_ingest(
        tmp_path,
        monkeypatch,
        test_database_url,
        "--embed-articles",
        "--chunking",
        "fixed",
        embedder=FakeEmbedder(),
    )

    assert code == cli.EXIT_STORAGE_ERROR
    assert article_counts(conn) == (3, 3)
    assert state(conn) is not None
    assert fixed_counts(conn) == (0, 0)
