"""``exegesis eval`` against a real PostgreSQL test database, after a real ingest."""

import json
import logging
from pathlib import Path
from typing import LiteralString

import psycopg
import pytest
from fake_embedder import FakeEmbedder
from integration.db_guard import SecretUrl

from exegesis import cli
from exegesis.infrastructure.postgres import connect
from exegesis.ingestion.normalize import normalize_text, text_hash

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

LAW_NO = 9999
QUESTION = "mor kitaplar hangi gün sayılır"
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


def ingest(directory: Path, *options: str, law_text: str = LAW_TEXT) -> int:
    (directory / f"{LAW_NO}.txt").write_text(law_text, encoding="utf-8")
    entry = {
        "kanun_no": LAW_NO,
        "kanun_adi": "Örnek Kütüphane Kanunu",
        "resmi_gazete_tarihi": "2000-01-01",
        "indirme_tarihi": "2026-12-02",
        "text_sha256": text_hash(normalize_text(law_text)),
    }
    manifest = directory / "sources.json"
    manifest.write_text(json.dumps({"sources": [entry]}), encoding="utf-8")
    return cli.main(
        [
            "ingest",
            "--chunking",
            "fixed",
            *options,
            "--manifest",
            str(manifest),
            "--raw-dir",
            str(directory),
        ],
        embedder=FakeEmbedder(),
    )


def evaluate(directory: Path, config: str = "fixed") -> int:
    item = {
        "id": "q001",
        "question": QUESTION,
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
            config,
            "--gold-set",
            str(gold_set),
            "--out-dir",
            str(directory / f"reports-{config}"),
        ],
        embedder=FakeEmbedder(),
    )


def recall(directory: Path, config: str) -> float:
    (path,) = (directory / f"reports-{config}").glob("*.json")
    value: float = json.loads(path.read_text(encoding="utf-8"))["recall_at_5"]
    return value


def use_database(monkeypatch: pytest.MonkeyPatch, url: SecretUrl) -> None:
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, url.reveal())


def test_eval_after_ingest_writes_a_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, test_database_url: SecretUrl
) -> None:
    use_database(monkeypatch, test_database_url)
    assert ingest(tmp_path) == cli.EXIT_OK

    assert evaluate(tmp_path) == cli.EXIT_OK

    (path,) = (tmp_path / "reports-fixed").glob("*.json")
    document = json.loads(path.read_text(encoding="utf-8"))
    assert (document["measured_count"], document["recall_at_5"], document["mrr_at_5"]) == (1, 1, 1)


# Each statement renames the articles of one table only, so the gold article can be
# found in the other table alone.
@pytest.mark.parametrize(
    ("spoil", "fixed_recall", "article_recall"),
    [
        ("UPDATE chunks_fixed SET madde_nolar = ARRAY['99']", 0, 1),
        ("UPDATE chunks SET madde_no = madde_no || '-x'", 1, 0),
    ],
    ids=["gold-article-only-in-chunks", "gold-article-only-in-chunks_fixed"],
)
def test_each_config_searches_its_own_table(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    conn: Connection,
    test_database_url: SecretUrl,
    spoil: LiteralString,
    fixed_recall: int,
    article_recall: int,
) -> None:
    use_database(monkeypatch, test_database_url)
    assert ingest(tmp_path, "--embed-articles") == cli.EXIT_OK
    conn.execute(spoil)

    assert evaluate(tmp_path, "fixed") == cli.EXIT_OK
    assert evaluate(tmp_path, "article") == cli.EXIT_OK

    assert (recall(tmp_path, "fixed"), recall(tmp_path, "article")) == (
        fixed_recall,
        article_recall,
    )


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


# Six articles, so k=5 has to leave one out. Only article 1 shares words with the question.
_SIX_ARTICLES = LAW_TEXT + "".join(
    f"Madde {number} - Bu kanun bütün raflara uygulanır.\n" for number in range(3, 7)
)
_SET_EMBEDDINGS = "UPDATE chunks SET embedding = %s::vector WHERE (madde_no = '1') = %s"


def test_hybrid_finds_by_text_what_the_vector_search_misses(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    conn: Connection,
    test_database_url: SecretUrl,
) -> None:
    use_database(monkeypatch, test_database_url)
    assert ingest(tmp_path, "--embed-articles", law_text=_SIX_ARTICLES) == cli.EXIT_OK
    (question,) = FakeEmbedder().embed([QUESTION])
    # Article 1 becomes the farthest vector from the question, all others the nearest.
    for vector, is_article_1 in ((question, False), ([-x for x in question], True)):
        conn.execute(_SET_EMBEDDINGS, (str(list(vector)), is_article_1))

    assert evaluate(tmp_path, "article") == cli.EXIT_OK
    assert evaluate(tmp_path, "hybrid") == cli.EXIT_OK

    assert (recall(tmp_path, "article"), recall(tmp_path, "hybrid")) == (0, 1)
    (path,) = (tmp_path / "reports-hybrid").glob("*.json")
    document = json.loads(path.read_text(encoding="utf-8"))
    assert document["retriever"] == "hybrid/chunks(rrf_k=60,depth=20)"


def test_hybrid_eval_reads_through_a_read_only_connection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, test_database_url: SecretUrl
) -> None:
    use_database(monkeypatch, test_database_url)
    assert ingest(tmp_path, "--embed-articles") == cli.EXIT_OK
    states: list[object] = []

    # The real connect; only the state of the connection it gives is looked at.
    def observing_connect(url: str, *, read_only: bool = False) -> Connection:
        connection = connect(url, read_only=read_only)
        states.append(connection.execute("SHOW transaction_read_only").fetchone())
        return connection

    monkeypatch.setattr(cli, "connect", observing_connect)

    assert evaluate(tmp_path, "hybrid") == cli.EXIT_OK

    assert states == [("on",)]


@pytest.mark.parametrize(
    "spoil",
    [
        "TRUNCATE chunks, chunks_sets",
        "UPDATE chunks SET embedding = NULL WHERE id = (SELECT min(id) FROM chunks)",
        "UPDATE chunks_sets SET embedding_model = 'other/model'",
    ],
    ids=["empty", "partly-embedded", "other-model"],
)
def test_hybrid_eval_of_an_unsearchable_index_exits_5_without_a_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    conn: Connection,
    test_database_url: SecretUrl,
    spoil: LiteralString,
) -> None:
    use_database(monkeypatch, test_database_url)
    assert ingest(tmp_path, "--embed-articles") == cli.EXIT_OK
    conn.execute(spoil)

    assert evaluate(tmp_path, "hybrid") == cli.EXIT_RETRIEVAL_ERROR

    assert list((tmp_path / "reports-hybrid").glob("*")) == []
