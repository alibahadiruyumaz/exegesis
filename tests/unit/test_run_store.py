"""The files of an answer run: written question by question, read back strictly."""

from dataclasses import replace
from pathlib import Path

import pytest
from run_records import answer_record, judgement_record, manifest

from exegesis.evaluation.run_store import (
    ANSWERS_FILE,
    RunError,
    append_answer,
    append_judgement,
    check_resumable,
    create_run,
    load_answers,
    load_judgements,
    load_run_manifest,
)


@pytest.fixture
def run(tmp_path: Path) -> Path:
    folder = tmp_path / "runs" / "r1"
    create_run(folder, manifest())
    return folder


def test_manifest_and_records_read_back_as_written(run: Path) -> None:
    append_answer(run, answer_record("q001"))
    append_answer(run, answer_record("q002", status="error", error_kind="llm_error"))
    append_judgement(run, judgement_record("q001"))

    assert load_run_manifest(run) == manifest()
    assert load_answers(run) == [
        answer_record("q001"),
        answer_record("q002", status="error", error_kind="llm_error"),
    ]
    assert load_judgements(run) == [judgement_record("q001")]


def test_a_run_without_records_has_none(run: Path) -> None:
    assert load_answers(run) == []
    assert load_judgements(run) == []


def test_each_record_is_one_line_on_disk_as_soon_as_it_is_appended(run: Path) -> None:
    append_answer(run, answer_record("q001", answer="iki\nsat\u0131r\u2028\u00fc\u00e7"))

    assert (run / ANSWERS_FILE).read_bytes().count(b"\n") == 1
    assert load_answers(run)[0].answer == "iki\nsat\u0131r\u2028\u00fc\u00e7"


def test_an_existing_run_folder_is_not_reused(run: Path) -> None:
    with pytest.raises(RunError):
        create_run(run, manifest())


@pytest.mark.parametrize(
    "line",
    [
        '{"id": "q002"',
        "[]",
        "{}",
        '{"id": "q002", "unknown": 1}',
    ],
    ids=["cut-off", "not-an-object", "missing-fields", "unknown-field"],
)
def test_refuses_a_broken_line_and_names_it(run: Path, line: str) -> None:
    append_answer(run, answer_record("q001"))
    with (run / ANSWERS_FILE).open("a", encoding="utf-8") as file:
        file.write(line)

    with pytest.raises(RunError, match="answers.jsonl, line 2"):
        load_answers(run)


@pytest.mark.parametrize(
    ("old", "new"),
    [('"attempt": 1', '"attempt": "1"'), ('"attempt": 1', '"attempt": true')],
)
def test_refuses_a_value_of_the_wrong_type(run: Path, old: str, new: str) -> None:
    append_answer(run, answer_record("q001"))
    path = run / ANSWERS_FILE
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")

    with pytest.raises(RunError, match="attempt"):
        load_answers(run)


def test_refuses_a_folder_without_a_manifest(tmp_path: Path) -> None:
    with pytest.raises(RunError, match="manifest.json"):
        load_run_manifest(tmp_path)


def test_a_run_resumes_under_another_commit_with_the_same_settings() -> None:
    check_resumable(manifest(), replace(manifest(), commit="f" * 40, created_at="later"))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("split", "test"),
        ("config", "hybrid"),
        ("k", 6),
        ("min_top_score", 0.5),
        ("gold_set_sha256", "0" * 64),
        ("src_tree", "0" * 40),
        ("embedding_model", "other"),
        ("embedding_revision", "2"),
        ("llm_model", "other"),
        ("llm_settings", {"max_tokens": 1}),
        ("llm_prompt_sha256", "0" * 64),
    ],
)
def test_a_run_does_not_resume_when_a_setting_differs(field: str, value: object) -> None:
    with pytest.raises(RunError, match=field):
        check_resumable(manifest(), replace(manifest(), **{field: value}))
