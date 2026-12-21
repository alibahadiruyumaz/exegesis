"""POST /ask end to end: the real app, real PostgreSQL retrieval and passages.

A real ingest (with the in-memory embedder) fills the test database; the question is
embedded by the same embedder, found by ``PgVectorSearch``, read back by
``PostgresPassageSource`` and checked by the real ``CitationValidator``. Only the LLM
provider and the embedder are fakes (ADR-0006). The ``conn`` and ``clean`` fixtures of
``tests/integration/conftest.py`` guard the database and empty it before each test.
"""

import json
from collections.abc import Sequence
from pathlib import Path

import psycopg
import pytest
from fake_embedder import FakeEmbedder
from fake_llm_provider import FakeLLMProvider
from fastapi.testclient import TestClient
from integration.db_guard import SecretUrl

from exegesis import cli
from exegesis.api.app import create_app
from exegesis.generation.disclaimer import DISCLAIMER
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import SNIPPET_LIMIT, AnswerService
from exegesis.infrastructure.postgres import ChunkIndex, PgVectorSearch, PostgresPassageSource
from exegesis.ingestion.normalize import normalize_text, text_hash
from exegesis.retrieval.vector import VectorRetriever

pytestmark = [pytest.mark.integration, pytest.mark.e2e]

Connection = psycopg.Connection[tuple[object, ...]]

LAW_NO = 9999
LAW_TEXT = """ÖRNEK KANUN
Madde 1 - Raf görevlisi her salı sabahı mor kitapları sayar.
Madde 2 - Bu kanun bütün raflara uygulanır.
"""
# Shares six words with article 1 and none with article 2 (cosine 0.75 and 0.0 with the
# in-memory embedder); the policy threshold is 0.5.
QUESTION = "Raf görevlisi her salı sabahı hangi kitapları sayar"
UNRELATED_QUESTION = "zebra kuantum fotosentez"
ANSWER_TEXT = "Raf görevlisi mor kitapları her salı sabahı sayar."


def reply(madde_no: str, *, no_source: bool = False) -> str:
    citations = [] if no_source else [{"kanun_no": LAW_NO, "madde_no": madde_no}]
    return json.dumps({"answer": ANSWER_TEXT, "citations": citations, "no_source": no_source})


@pytest.fixture
def ingested(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, test_database_url: SecretUrl) -> None:
    """Run the real ingest of one two-article law into the guarded test database."""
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

    exit_code = cli.main(
        [
            "ingest",
            "--embed-articles",
            "--manifest",
            str(manifest),
            "--raw-dir",
            str(tmp_path),
        ],
        embedder=FakeEmbedder(),
    )

    assert exit_code == cli.EXIT_OK


def client(conn: Connection, replies: Sequence[str]) -> TestClient:
    service = AnswerService(
        retriever=VectorRetriever(PgVectorSearch(conn, ChunkIndex.ARTICLE), FakeEmbedder()),
        passages=PostgresPassageSource(conn, ChunkIndex.ARTICLE),
        llm=FakeLLMProvider(replies),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )
    return TestClient(create_app(service), raise_server_exceptions=False)


def stored_text(conn: Connection, madde_no: str) -> str:
    row = conn.execute(
        "SELECT metin FROM chunks WHERE kanun_no = %s AND madde_no = %s", (LAW_NO, madde_no)
    ).fetchone()
    assert row is not None
    return str(row[0])


@pytest.mark.usefixtures("ingested")
def test_answers_with_the_snippet_read_from_the_database(conn: Connection) -> None:
    response = client(conn, [reply("1")]).post("/ask", json={"question": QUESTION})

    assert response.status_code == 200
    body = response.json()
    assert body["refused"] is False
    assert body["reason"] is None
    assert body["answer"] == ANSWER_TEXT
    assert body["disclaimer"] == DISCLAIMER
    assert body["citations"] == [
        {"kanun_no": LAW_NO, "madde_no": "1", "snippet": stored_text(conn, "1")[:SNIPPET_LIMIT]}
    ]
    assert body["request_id"] == response.headers["X-Request-ID"]


@pytest.mark.usefixtures("ingested")
def test_refuses_before_asking_the_model_when_no_article_is_close(conn: Connection) -> None:
    # The refusal comes from RefusalPolicy: the best retrieved score is 0.0, below 0.5.
    # The fake provider has no reply, so a call to it would be an LLMError (503), not a 200.
    response = client(conn, []).post("/ask", json={"question": UNRELATED_QUESTION})

    assert response.status_code == 200
    body = response.json()
    assert (body["refused"], body["reason"]) == (True, "low_retrieval")
    assert (body["answer"], body["citations"]) == ("", [])


@pytest.mark.usefixtures("ingested")
def test_refuses_with_no_source_when_the_model_says_it_found_none(conn: Connection) -> None:
    # The refusal comes from the fake provider's reply ("no_source": true). The policy let
    # the question through: article 1 scores 0.75, above 0.5.
    response = client(conn, [reply("1", no_source=True)]).post("/ask", json={"question": QUESTION})

    assert response.status_code == 200
    body = response.json()
    assert (body["refused"], body["reason"]) == (True, "no_source")
    assert (body["answer"], body["citations"]) == ("", [])


@pytest.mark.usefixtures("ingested")
def test_is_unverified_when_the_model_cites_an_article_that_was_not_retrieved(
    conn: Connection,
) -> None:
    # Article 99 is in neither retrieved passage; the second reply is as bad as the first.
    response = client(conn, [reply("99"), reply("99")]).post("/ask", json={"question": QUESTION})

    assert response.status_code == 200
    body = response.json()
    assert (body["refused"], body["reason"]) == (True, "unverified")
    assert (body["answer"], body["citations"]) == ("", [])


def test_answers_503_with_a_request_id_when_nothing_is_indexed(conn: Connection) -> None:
    response = client(conn, []).post("/ask", json={"question": QUESTION})

    assert response.status_code == 503
    body = response.json()
    assert body == {"error": "service_unavailable", "request_id": response.headers["X-Request-ID"]}
    assert "indexed" not in response.text
