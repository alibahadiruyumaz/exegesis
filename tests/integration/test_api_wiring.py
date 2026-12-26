"""The production wiring of ``POST /ask`` against a real PostgreSQL.

Only the embedder and the model are fakes. Every question opens its own connection.
"""

import json
import time
from pathlib import Path

import psycopg
import pytest
from fake_embedder import FakeEmbedder
from fake_llm_provider import FakeLLMProvider
from fastapi.testclient import TestClient
from integration.db_guard import SecretUrl

from exegesis import cli
from exegesis.api.main import build_app
from exegesis.infrastructure.postgres import connect_for_question
from exegesis.ingestion.normalize import normalize_text, text_hash

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

LAW_NO = 9999
LAW_TEXT = "ÖRNEK KANUN\nMadde 1 - Raf görevlisi her salı sabahı mor kitapları sayar.\n"
QUESTION = "Raf görevlisi her salı sabahı hangi kitapları sayar"
REPLY = json.dumps(
    {
        "answer": "Mor kitapları.",
        "citations": [{"kanun_no": LAW_NO, "madde_no": "1"}],
        "no_source": False,
    }
)
_OTHER_SESSIONS = """
SELECT count(*) FROM pg_stat_activity
WHERE datname = current_database() AND backend_type = 'client backend'
  AND pid <> pg_backend_pid()
"""


@pytest.fixture
def ingested(
    conn: Connection,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    test_database_url: SecretUrl,
) -> None:
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, test_database_url.reveal())
    (tmp_path / f"{LAW_NO}.txt").write_text(LAW_TEXT, encoding="utf-8")
    entry = {
        "kanun_no": LAW_NO,
        "kanun_adi": "Örnek Kütüphane Kanunu",
        "resmi_gazete_tarihi": "2000-01-01",
        "indirme_tarihi": "2026-12-02",
        "text_sha256": text_hash(normalize_text(LAW_TEXT)),
    }
    manifest = tmp_path / "sources.json"
    manifest.write_text(json.dumps({"sources": [entry]}), encoding="utf-8")
    arguments = ["ingest", "--embed-articles", "--manifest", str(manifest)]
    exit_code = cli.main([*arguments, "--raw-dir", str(tmp_path)], embedder=FakeEmbedder())
    assert exit_code == cli.EXIT_OK


def other_sessions(conn: Connection) -> int:
    row = conn.execute(_OTHER_SESSIONS).fetchone()
    assert row is not None
    return int(str(row[0]))


@pytest.mark.usefixtures("ingested")
def test_answers_from_the_database_and_leaves_no_connection_open(
    conn: Connection, test_database_url: SecretUrl
) -> None:
    app = build_app(test_database_url.reveal(), FakeEmbedder(), FakeLLMProvider([REPLY] * 3))
    before = other_sessions(conn)

    with TestClient(app) as client:
        responses = [client.post("/ask", json={"question": QUESTION}) for _ in range(3)]

        assert [response.status_code for response in responses] == [200] * 3
        assert responses[0].json()["citations"][0]["madde_no"] == "1"
        # A closed session disappears from the view a moment later.
        deadline = time.monotonic() + 5
        while other_sessions(conn) > before and time.monotonic() < deadline:
            time.sleep(0.05)
        assert other_sessions(conn) <= before


def test_a_question_reads_only_and_cannot_wait_for_long(test_database_url: SecretUrl) -> None:
    with connect_for_question(test_database_url.reveal()) as connection:
        read_only = connection.execute("SHOW default_transaction_read_only").fetchone()
        limit = connection.execute("SHOW statement_timeout").fetchone()

    assert read_only == ("on",)
    assert limit == ("5s",)
