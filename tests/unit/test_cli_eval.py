"""``exegesis eval`` with in-memory searches: no database, no model, no .env.

Where a database would be reached, the URL is malformed (an IPv6 host without its
closing bracket), so libpq rejects it before any connection attempt.
"""

import json
import logging
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import fmean
from typing import Any

import pytest
from embedder_doubles import FailingEmbedder
from fake_chunk_search import FakeChunkSearch
from fake_embedder import FakeEmbedder
from fake_text_search import FakeTextSearch
from git_repo import init_repository
from search_contract import SeedChunk

from exegesis import cli
from exegesis.ingestion.ports import (
    EMBEDDING_DIMENSION,
    Embedder,
    EmbeddingError,
    EmbeddingIdentity,
)

FAKE_PASSWORD = "FakePass-4f1c9e"
MALFORMED_URL = f"postgresql://exegesis:{FAKE_PASSWORD}@[::1/exegesis"
QUESTION = "mor kitaplar hangi gün sayılır"
LAW_NO = 4857
NOW = datetime(2026, 12, 11, 12, 30, 5, tzinfo=UTC)


def gold_item(item_id: str, split: str, madde_no: str) -> dict[str, object]:
    return {
        "id": item_id,
        "question": QUESTION,
        "split": split,
        "answerable": True,
        "expected": [{"kanun_no": LAW_NO, "madde_no": madde_no, "fikra_no": None}],
        "reference_answer": "Salı günü.",
        "verification": {
            "status": "verified",
            "verified_by": "tester",
            "verified_on": "2026-12-11",
            "note": None,
        },
        "batch": "test",
    }


def write_gold_set(path: Path, *items: dict[str, object]) -> Path:
    path.write_text("".join(json.dumps(item) + "\n" for item in items), encoding="utf-8")
    return path


@pytest.fixture
def gold_set(tmp_path: Path) -> Path:
    # Article 99 is only in the sixth chunk, so k=5 misses it. The test question
    # would be a hit, so measuring the test split would change the means.
    return write_gold_set(
        tmp_path / "gold.jsonl",
        gold_item("q001", "dev", "1"),
        gold_item("q002", "dev", "99"),
        gold_item("q003", "test", "1"),
    )


@pytest.fixture
def search() -> FakeChunkSearch:
    near = FakeEmbedder().embed([QUESTION])[0]
    far = (0.0,) * EMBEDDING_DIMENSION
    index = FakeChunkSearch()
    chunks = [SeedChunk(("1",), near)] * 5 + [SeedChunk(("99",), far)]
    index.add_law(LAW_NO, chunks, FakeEmbedder().identity)
    return index


@pytest.fixture
def text_search() -> FakeTextSearch:
    # Same positions as in `search`: only the sixth chunk, article 99, shares a word.
    index = FakeTextSearch()
    index.add_law(LAW_NO, [("1", "kedi")] * 5 + [("99", QUESTION)])
    return index


@pytest.fixture(autouse=True)
def _log_info(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)


def run_eval(
    gold_set: Path,
    out_dir: Path,
    search: FakeChunkSearch | None,
    embedder: Embedder | None = None,
    config: str = "fixed",
    text_search: FakeTextSearch | None = None,
) -> int:
    return cli.main(
        ["eval", "--config", config, "--gold-set", str(gold_set), "--out-dir", str(out_dir)],
        embedder=embedder or FakeEmbedder(),
        search=search,
        text_search=text_search,
    )


def reports(out_dir: Path) -> Sequence[Path]:
    return sorted(out_dir.glob("*"))


def json_report(out_dir: Path) -> dict[str, object]:
    (path,) = out_dir.glob("*.json")
    document: dict[str, object] = json.loads(path.read_text(encoding="utf-8"))
    return document


@pytest.mark.parametrize(
    ("config", "retriever", "recall", "mrr"),
    [
        ("fixed", "vector/chunks_fixed", 0.5, 0.5),
        ("article", "vector/chunks", 0.5, 0.5),
        # The text search lifts article 99 to rank 1, so article 1 comes second.
        ("hybrid", "hybrid/chunks(rrf_k=60,depth=20)", 1.0, 0.75),
    ],
)
def test_writes_both_reports_for_the_dev_questions_at_k_5_without_a_database_url(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    gold_set: Path,
    search: FakeChunkSearch,
    text_search: FakeTextSearch,
    config: str,
    retriever: str,
    recall: float,
    mrr: float,
) -> None:
    monkeypatch.delenv(cli.DATABASE_URL_VARIABLE, raising=False)
    out_dir = tmp_path / "reports"

    code = run_eval(gold_set, out_dir, search, config=config, text_search=text_search)

    assert code == cli.EXIT_OK
    assert [path.suffix for path in reports(out_dir)] == [".json", ".md"]
    document = json_report(out_dir)
    expected = {
        "config": config,
        "split": "dev",
        "k": 5,
        "recall_at_5": recall,
        "mrr_at_5": mrr,
        "measured_count": 2,
        "retriever": retriever,
        "embedding_model": "fake-hash-embedder",
        "embedding_revision": "1",
    }
    assert {key: document[key] for key in expected} == expected


@pytest.mark.parametrize("config", ["fixed", "article", "hybrid"])
def test_report_lists_the_dev_questions_and_no_test_question(
    tmp_path: Path,
    gold_set: Path,
    search: FakeChunkSearch,
    text_search: FakeTextSearch,
    config: str,
) -> None:
    out_dir = tmp_path / "reports"

    code = run_eval(gold_set, out_dir, search, config=config, text_search=text_search)

    assert code == cli.EXIT_OK
    document: dict[str, Any] = json_report(out_dir)
    questions = document["questions"]
    assert [question["id"] for question in questions] == ["q001", "q002"]
    assert fmean(q["recall_at_5"] for q in questions) == document["recall_at_5"]
    assert fmean(q["reciprocal_rank_at_5"] for q in questions) == document["mrr_at_5"]
    assert all("q003" not in path.read_text(encoding="utf-8") for path in reports(out_dir))


def test_hybrid_config_without_text_search_exits_2(
    tmp_path: Path,
    gold_set: Path,
    search: FakeChunkSearch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    out_dir = tmp_path / "reports"

    code = run_eval(gold_set, out_dir, search, config="hybrid")

    assert code == cli.EXIT_USAGE_ERROR
    assert reports(out_dir) == []
    assert "the hybrid config needs a text search" in caplog.text


def test_does_not_connect_when_a_search_is_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, gold_set: Path, search: FakeChunkSearch
) -> None:
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, MALFORMED_URL)

    assert run_eval(gold_set, tmp_path / "reports", search) == cli.EXIT_OK


def test_report_is_stamped_with_the_time_of_the_clock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, gold_set: Path, search: FakeChunkSearch
) -> None:
    monkeypatch.setattr(cli, "_now", lambda: NOW)
    out_dir = tmp_path / "reports"

    assert run_eval(gold_set, out_dir, search) == cli.EXIT_OK

    assert json_report(out_dir)["created_at"] == "2026-12-11T12:30:05Z"
    assert all("20261211T123005Z" in path.name for path in reports(out_dir))


def test_clock_gives_the_current_time_in_utc() -> None:
    value = cli._now()

    assert value.utcoffset() == timedelta(0)
    assert abs(datetime.now(UTC) - value) < timedelta(minutes=5)


def test_report_records_an_unknown_dirty_commit_outside_a_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, gold_set: Path, search: FakeChunkSearch
) -> None:
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    monkeypatch.chdir(tmp_path)
    out_dir = tmp_path / "reports"

    assert run_eval(gold_set, out_dir, search) == cli.EXIT_OK

    document = json_report(out_dir)
    assert (document["commit"], document["dirty"]) == ("unknown", True)


def test_report_records_the_commit_of_a_clean_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, gold_set: Path, search: FakeChunkSearch
) -> None:
    repository = tmp_path / "repository"
    head = init_repository(repository)
    monkeypatch.chdir(repository)
    out_dir = tmp_path / "reports"

    assert run_eval(gold_set, out_dir, search) == cli.EXIT_OK

    document = json_report(out_dir)
    assert (document["commit"], document["dirty"]) == (head, False)


@pytest.mark.parametrize(
    "options",
    [
        [],
        ["--config", "fts"],
        ["--config", "fixed", "--split", "train"],
        ["--config", "fixed", "--k", "10"],
    ],
    ids=["no-config", "unknown-config", "split", "k"],
)
def test_rejects_unsupported_options_with_usage_error(options: list[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(["eval", *options])

    assert stop.value.code == cli.EXIT_USAGE_ERROR


def test_missing_database_url_is_a_usage_error_without_a_search(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    gold_set: Path,
) -> None:
    monkeypatch.delenv(cli.DATABASE_URL_VARIABLE, raising=False)

    assert run_eval(gold_set, tmp_path / "reports", None) == cli.EXIT_USAGE_ERROR
    assert "error: EXEGESIS_DATABASE_URL is not set" in caplog.text


def test_unreadable_gold_set_exits_1_before_connecting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, MALFORMED_URL)

    code = run_eval(tmp_path / "missing.jsonl", tmp_path / "reports", None)

    assert code == cli.EXIT_DATA_ERROR
    assert "missing.jsonl: cannot read file" in caplog.text
    assert "cannot connect" not in caplog.text


def test_gold_set_without_a_dev_question_exits_1(tmp_path: Path, search: FakeChunkSearch) -> None:
    only_test = write_gold_set(tmp_path / "gold.jsonl", gold_item("q001", "test", "1"))
    out_dir = tmp_path / "reports"

    assert run_eval(only_test, out_dir, search) == cli.EXIT_DATA_ERROR
    assert reports(out_dir) == []


def test_existing_report_is_not_overwritten_and_exits_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, gold_set: Path, search: FakeChunkSearch
) -> None:
    monkeypatch.setattr(cli, "_now", lambda: NOW)
    out_dir = tmp_path / "reports"
    assert run_eval(gold_set, out_dir, search) == cli.EXIT_OK
    before = [path.read_bytes() for path in reports(out_dir)]

    assert run_eval(gold_set, out_dir, search) == cli.EXIT_DATA_ERROR

    assert [path.read_bytes() for path in reports(out_dir)] == before


def test_empty_index_exits_5_without_a_report(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, gold_set: Path
) -> None:
    out_dir = tmp_path / "reports"

    assert run_eval(gold_set, out_dir, FakeChunkSearch()) == cli.EXIT_RETRIEVAL_ERROR
    assert "nothing is indexed" in caplog.text
    assert reports(out_dir) == []


def test_embedder_failure_exits_4_without_a_report(
    tmp_path: Path, gold_set: Path, search: FakeChunkSearch
) -> None:
    out_dir = tmp_path / "reports"

    code = run_eval(gold_set, out_dir, search, FailingEmbedder())

    assert code == cli.EXIT_EMBEDDING_ERROR
    assert reports(out_dir) == []


def test_unreachable_database_exits_3_without_connection_details(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    gold_set: Path,
) -> None:
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, MALFORMED_URL)

    code = run_eval(gold_set, tmp_path / "reports", None)

    assert code == cli.EXIT_STORAGE_ERROR
    assert "error: cannot connect to the database (ProgrammingError)" in caplog.text
    assert FAKE_PASSWORD not in caplog.text and "::1" not in caplog.text


@pytest.mark.parametrize(
    ("identities", "message"),
    [
        ((), "nothing is indexed"),
        ((FakeEmbedder().identity, None), "another embedding model or revision"),
        ((EmbeddingIdentity("other/model", "1"),), "another embedding model or revision"),
    ],
    ids=["empty", "partly-embedded", "other-model"],
)
def test_hybrid_config_exits_5_on_an_index_the_vector_side_cannot_search(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
    gold_set: Path,
    text_search: FakeTextSearch,
    identities: tuple[EmbeddingIdentity | None, ...],
    message: str,
) -> None:
    # The text search still matches: there is no fallback to it alone.
    index = FakeChunkSearch()
    chunk = SeedChunk(("1",), FakeEmbedder().embed([QUESTION])[0])
    for offset, identity in enumerate(identities):
        index.add_law(LAW_NO + offset, [chunk], identity)
    out_dir = tmp_path / "reports"

    code = run_eval(gold_set, out_dir, index, config="hybrid", text_search=text_search)

    assert code == cli.EXIT_RETRIEVAL_ERROR
    assert message in caplog.text
    assert reports(out_dir) == []


def test_embedder_that_cannot_be_built_exits_4_without_a_report(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    gold_set: Path,
    search: FakeChunkSearch,
) -> None:
    def broken() -> Embedder:
        raise EmbeddingError("cannot build the embedder")

    monkeypatch.setattr(cli, "_local_embedder", broken)
    out_dir = tmp_path / "reports"
    argv = ["eval", "--config", "fixed", "--gold-set", str(gold_set), "--out-dir", str(out_dir)]

    assert cli.main(argv, search=search) == cli.EXIT_EMBEDDING_ERROR
    assert "cannot build the embedder" in caplog.text
    assert reports(out_dir) == []
