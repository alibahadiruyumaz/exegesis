import json
import re
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path

import pytest
from embedder_doubles import FailingEmbedder

from exegesis.evaluation.gold_set import Split
from exegesis.evaluation.report import (
    EvalReport,
    ReportError,
    build_report,
    file_sha256,
    render_json,
    render_markdown,
    report_stem,
    write_report,
)
from exegesis.evaluation.retrieval_eval import RetrievalReport
from exegesis.ingestion.ports import EmbeddingIdentity

COMMIT = "0123456789abcdef0123456789abcdef01234567"
CREATED_AT = datetime(2026, 12, 11, 15, 30, 5, tzinfo=timezone(timedelta(hours=3)))
IDENTITY = EmbeddingIdentity("some/model", "rev-9")
STEM = "fixed-dev-20261211T123005Z-0123456"


def _result(measured_count: int = 7) -> RetrievalReport:
    # Every number differs, so a swapped field cannot go unnoticed.
    return RetrievalReport(
        k=5,
        measured_splits=frozenset({Split.DEV}),
        recall=0.75,
        mrr=0.625,
        measured_count=measured_count,
        unanswerable_count=3,
        draft_count=2,
    )


def _report(
    measured_count: int = 7, commit: str = COMMIT, dirty: bool = True, config: str = "fixed"
) -> EvalReport:
    # The embedder fails on every embed call: a report needs its identity only.
    return build_report(
        _result(measured_count),
        FailingEmbedder(IDENTITY),
        config=config,
        retriever="vector/chunks_fixed",
        gold_set_sha256="a" * 64,
        commit=commit,
        dirty=dirty,
        created_at=CREATED_AT,
    )


def test_report_takes_the_embedding_identity_without_embedding_anything() -> None:
    report = _report()

    assert (report.embedding_model, report.embedding_revision) == ("some/model", "rev-9")


def test_report_json_carries_every_field() -> None:
    document = json.loads(render_json(_report()))

    bias_note = document.pop("bias_note")
    assert "n=7" in bias_note
    assert document == {
        "config": "fixed",
        "split": "dev",
        "k": 5,
        "recall_at_5": 0.75,
        "mrr_at_5": 0.625,
        "measured_count": 7,
        "unanswerable_count": 3,
        "draft_count": 2,
        "retriever": "vector/chunks_fixed",
        "embedding_model": "some/model",
        "embedding_revision": "rev-9",
        "created_at": "2026-12-11T12:30:05Z",
        "commit": COMMIT,
        "dirty": True,
        "gold_set_sha256": "a" * 64,
    }


@pytest.mark.parametrize("dirty", [False, True])
def test_report_says_whether_the_tree_was_dirty(dirty: bool) -> None:
    report = _report(dirty=dirty)

    assert report.dirty is dirty
    assert json.loads(render_json(report))["dirty"] is dirty
    text = render_markdown(report)
    assert f"dirty: {str(dirty).lower()}" in text
    assert f"dirty: {str(not dirty).lower()}" not in text


def test_report_markdown_shows_the_scores_and_their_origin() -> None:
    text = render_markdown(_report())

    for expected in (
        "Recall@5",
        "0.7500",
        "MRR@5",
        "0.6250",
        "some/model",
        "rev-9",
        COMMIT,
        "a" * 64,
        "2026-12-11T12:30:05Z",
    ):
        assert expected in text


@pytest.mark.parametrize(
    ("label", "value"),
    [
        ("Recall@5", "0.7500"),
        ("MRR@5", "0.6250"),
        ("measured_count", "7"),
        ("unanswerable_count", "3"),
        ("draft_count", "2"),
        ("config", "fixed"),
        ("split", "dev"),
        ("k", "5"),
        ("retriever", "vector/chunks_fixed"),
    ],
)
def test_report_markdown_puts_each_value_on_the_line_of_its_label(label: str, value: str) -> None:
    text = render_markdown(_report())

    # Only punctuation and spaces may sit around the label and the value, on one line.
    gap = r"[^\w\n]"
    line = rf"^{gap}*{re.escape(label)}{gap}+{re.escape(value)}{gap}*$"
    assert re.search(line, text, re.MULTILINE), f"no line says {label}: {value}"


@pytest.mark.parametrize(
    ("config", "said", "not_said"),
    [
        ("fixed", "A, Recall'da madde bazlı yapılandırmalara göre avantajlı", "dezavantajlı"),
        ("article", "B, Recall'da A'ya göre dezavantajlı", "A, Recall'da madde bazlı"),
        ("hybrid", "C, Recall'da A'ya göre dezavantajlı", "B, Recall'da A'ya göre"),
    ],
)
def test_report_states_the_chunk_bias_of_its_config(config: str, said: str, not_said: str) -> None:
    report = _report(config=config)

    for text in (render_markdown(report), render_json(report)):
        assert "`k` parça sayısıdır" in text
        assert said in text
        assert not_said not in text


@pytest.mark.parametrize("config", ["fixed", "article", "hybrid"])
@pytest.mark.parametrize(("measured_count", "other"), [(7, 12), (12, 7)])
def test_report_sample_size_note_follows_the_measured_count(
    measured_count: int, other: int, config: str
) -> None:
    report = _report(measured_count=measured_count, config=config)

    for text in (render_markdown(report), render_json(report)):
        assert f"n={measured_count}" in text
        assert f"n={other}" not in text


def test_hybrid_report_says_one_article_can_take_several_of_the_k_places() -> None:
    report = _report(config="hybrid")

    for text in (render_markdown(report), render_json(report)):
        assert "Aynı maddenin birden çok parçası ilk k'da birden çok yer tutabilir" in text


def test_report_markdown_warns_that_the_gold_set_hash_depends_on_line_endings() -> None:
    assert "autocrlf" in render_markdown(_report())


def test_gold_set_hash_is_taken_from_the_raw_bytes(tmp_path: Path) -> None:
    path = tmp_path / "gold.jsonl"
    path.write_bytes(b'{"id": "q001"}\r\n')

    # Reading as text would turn CRLF into LF and give another hash.
    assert file_sha256(path) == sha256(b'{"id": "q001"}\r\n').hexdigest()


def test_gold_set_hash_differs_between_lf_and_crlf_line_endings(tmp_path: Path) -> None:
    lf, crlf = tmp_path / "lf.jsonl", tmp_path / "crlf.jsonl"
    lf.write_bytes(b'{"id": "q001"}\n{"id": "q002"}\n')
    crlf.write_bytes(b'{"id": "q001"}\r\n{"id": "q002"}\r\n')

    assert file_sha256(lf) == sha256(lf.read_bytes()).hexdigest()
    assert file_sha256(crlf) == sha256(crlf.read_bytes()).hexdigest()
    assert file_sha256(lf) != file_sha256(crlf)


def test_report_name_has_a_utc_timestamp_and_the_short_commit_without_colons() -> None:
    stem = report_stem(_report())

    assert stem == STEM
    assert ":" not in stem
    assert re.fullmatch(r"fixed-dev-\d{8}T\d{6}Z-[0-9a-f]{7}", stem)


def test_report_name_keeps_an_unknown_commit_readable() -> None:
    assert report_stem(_report(commit="unknown")).endswith("-unknown")


def test_writes_the_json_and_markdown_reports(tmp_path: Path) -> None:
    out_dir = tmp_path / "eval" / "reports"
    report = _report()

    paths = write_report(report, out_dir)

    assert paths == (out_dir / f"{STEM}.json", out_dir / f"{STEM}.md")
    assert paths[0].read_text(encoding="utf-8") == render_json(report)
    assert paths[1].read_text(encoding="utf-8") == render_markdown(report)


@pytest.mark.parametrize("suffix", ["json", "md"])
def test_never_overwrites_an_existing_report(tmp_path: Path, suffix: str) -> None:
    existing = tmp_path / f"{STEM}.{suffix}"
    existing.write_text("earlier run", encoding="utf-8")

    with pytest.raises(ReportError):
        write_report(replace(_report(), recall_at_5=0.1), tmp_path)

    assert existing.read_text(encoding="utf-8") == "earlier run"


def test_names_the_json_left_behind_when_the_markdown_cannot_be_written(tmp_path: Path) -> None:
    # A folder where the Markdown file should go: the JSON is written, the Markdown is not.
    (tmp_path / f"{STEM}.md").mkdir()
    report = _report()

    with pytest.raises(ReportError) as raised:
        write_report(report, tmp_path)

    left_behind = tmp_path / f"{STEM}.json"
    assert str(left_behind) in str(raised.value)
    assert left_behind.read_text(encoding="utf-8") == render_json(report)


def test_reports_an_unwritable_output_folder_as_report_error(tmp_path: Path) -> None:
    not_a_folder = tmp_path / "reports"
    not_a_folder.write_text("a file", encoding="utf-8")

    with pytest.raises(ReportError):
        write_report(_report(), not_a_folder)
