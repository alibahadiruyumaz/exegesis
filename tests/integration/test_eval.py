"""``exegesis eval`` against a real PostgreSQL test database, after a real ingest."""

import json
import logging
from pathlib import Path

import psycopg
import pytest
from fake_embedder import FakeEmbedder
from integration.db_guard import SecretUrl

from exegesis import cli
from exegesis.ingestion.normalize import normalize_text, text_hash

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

LAW_NO = 9999
LAW_TEXT = """ÖRNEK KANUN
Madde 1 - Raf görevlisi her salı sabahı mor kitapları sayar.
Madde 2 - Bu kanun bütün raflara uygulanır.
"""
_ROWS = [
    "SELECT * FROM laws ORDER BY kanun_no",
    "SELECT * FROM chunks ORDER BY id",
    "SELECT * FROM chunks_fixed ORDER BY id",
    "SELECT * FROM chunks_fixed_sets ORDER BY kanun_no",
]
_FIXED_TABLE = "SELECT to_regclass('public.chunks_fixed')"


@pytest.fixture(autouse=True)
def _log_info(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)


def ingest(directory: Path) -> int:
    (directory / f"{LAW_NO}.txt").write_text(LAW_TEXT, encoding="utf-8")
    entry = {
        "kanun_no": LAW_NO,
        "kanun_adi": "Örnek Kütüphane Kanunu",
        "resmi_gazete_tarihi": "2000-01-01",
        "indirme_tarihi": "2026-12-02",
        "text_sha256": text_hash(normalize_text(LAW_TEXT)),
    }
    manifest = directory / "sources.json"
    manifest.write_text(json.dumps({"sources": [entry]}), encoding="utf-8")
    return cli.main(
        ["ingest", "--chunking", "fixed", "--manifest", str(manifest), "--raw-dir", str(directory)],
        embedder=FakeEmbedder(),
    )


def evaluate(directory: Path) -> int:
    item = {
        "id": "q001",
        "question": "mor kitaplar hangi gün sayılır",
        "split": "dev",
        "answerable": True,
        "expected": [{"kanun_no": LAW_NO, "madde_no": "1", "fikra_no": None}],
        "reference_answer": "Salı günü.",
        "verification": {
            "status": "verified",
            "verified_by": "tester",
            "verified_on": "2026-12-11",
            "note": None,
        },
        "batch": "test",
    }
    gold_set = directory / "gold.jsonl"
    gold_set.write_text(json.dumps(item) + "\n", encoding="utf-8")
    return cli.main(
        [
            "eval",
            "--config",
            "fixed",
            "--gold-set",
            str(gold_set),
            "--out-dir",
            str(directory / "reports"),
        ],
        embedder=FakeEmbedder(),
    )


def use_database(monkeypatch: pytest.MonkeyPatch, url: SecretUrl) -> None:
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, url.reveal())


def test_eval_after_ingest_writes_a_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, test_database_url: SecretUrl
) -> None:
    use_database(monkeypatch, test_database_url)
    assert ingest(tmp_path) == cli.EXIT_OK

    assert evaluate(tmp_path) == cli.EXIT_OK

    (path,) = (tmp_path / "reports").glob("*.json")
    document = json.loads(path.read_text(encoding="utf-8"))
    assert (document["measured_count"], document["recall_at_5"], document["mrr_at_5"]) == (1, 1, 1)


def test_eval_changes_nothing_in_the_database(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    conn: Connection,
    test_database_url: SecretUrl,
) -> None:
    use_database(monkeypatch, test_database_url)
    assert ingest(tmp_path) == cli.EXIT_OK
    before = [conn.execute(query).fetchall() for query in _ROWS]

    assert evaluate(tmp_path) == cli.EXIT_OK

    assert [conn.execute(query).fetchall() for query in _ROWS] == before


def test_eval_of_empty_tables_exits_5(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, test_database_url: SecretUrl
) -> None:
    use_database(monkeypatch, test_database_url)

    assert evaluate(tmp_path) == cli.EXIT_RETRIEVAL_ERROR


def test_eval_without_the_fixed_tables_exits_3_and_creates_none(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    empty_database: SecretUrl,
) -> None:
    use_database(monkeypatch, empty_database)

    assert evaluate(tmp_path) == cli.EXIT_STORAGE_ERROR

    assert "UndefinedTable" in caplog.text
    assert empty_database.reveal() not in caplog.text
    with psycopg.connect(empty_database.reveal()) as connection:
        assert connection.execute(_FIXED_TABLE).fetchone() == (None,)
