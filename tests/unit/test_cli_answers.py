"""``eval --answers`` and ``judge`` end to end, with fakes for the models and the index.

No database, model, network or ``.env``. Each test runs inside its own git
repository, which is what the clean tree check reads.
"""

import json
import logging
import shutil
from pathlib import Path
from typing import Any

import pytest
from fake_chunk_search import FakeChunkSearch
from fake_embedder import FakeEmbedder
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from git_repo import git, init_repository
from search_contract import SeedChunk

from exegesis import cli
from exegesis.evaluation import judge as judge_prompt
from exegesis.generation.ports import LLMProvider

QUESTION = "mor kitaplar hangi gün sayılır"
TEXT = "Mor kitaplar salı günü sayılır."
ANSWER = json.dumps(
    {"answer": "Salı.", "citations": [{"kanun_no": 4857, "madde_no": "1"}], "no_source": False}
)
VERDICT = json.dumps({"claims": [{"claim": "Salı günü sayılır.", "supported": True}]})


def gold_line(item_id: str, split: str) -> str:
    return json.dumps(
        {
            "id": item_id,
            "question": QUESTION,
            "split": split,
            "answerable": True,
            "expected": [{"kanun_no": 4857, "madde_no": "1", "fikra_no": None}],
            "reference_answer": "Salı.",
            "verification": {
                "status": "verified",
                "verified_by": "t",
                "verified_on": "2026-12-11",
                "note": None,
            },
            "batch": "t",
        }
    )


@pytest.fixture
def repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    directory = tmp_path / "repository"
    init_repository(directory)
    (directory / "src").mkdir()
    (directory / "src" / "module.py").write_text("x = 1\n", encoding="utf-8")
    (directory / "eval").mkdir()
    gold = gold_line("q001", "dev") + "\n" + gold_line("q002", "test") + "\n"
    (directory / "eval" / "gold_set.jsonl").write_text(gold, encoding="utf-8")
    git(directory, "add", "src", "eval")
    git(directory, "commit", "--quiet", "-m", "content")
    monkeypatch.chdir(directory)
    monkeypatch.delenv(cli.DATABASE_URL_VARIABLE, raising=False)
    return directory


@pytest.fixture(autouse=True)
def _log_info(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)


def search() -> FakeChunkSearch:
    index = FakeChunkSearch()
    vector = FakeEmbedder().embed([QUESTION])[0]
    index.add_law(4857, [SeedChunk(("1",), vector)], FakeEmbedder().identity)
    return index


PASSAGES = FakePassageSource({(4857, 0): TEXT})


def answer(*options: str, llm: LLMProvider | None = None, threshold: str | None = "0.5") -> int:
    argv = ["eval", "--config", "article", "--answers", *options]
    if threshold is not None:
        argv += ["--min-top-score", threshold]
    return cli.main(
        argv,
        embedder=FakeEmbedder(),
        search=search(),
        llm=llm or FakeLLMProvider([ANSWER]),
        passages=PASSAGES,
    )


def judge(run: Path, verdicts: int = 1) -> int:
    return cli.main(
        ["judge", "--run", str(run)],
        judge=FakeLLMProvider([VERDICT] * verdicts),
        passages=PASSAGES,
    )


def only_run(repository: Path) -> Path:
    (run,) = (repository / "eval" / "runs").iterdir()
    return run


def lines(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def reports(repository: Path) -> list[Path]:
    return sorted((repository / "eval" / "reports").glob("answers-*.json"))


def test_answers_the_dev_questions_and_judges_them_into_a_report(repository: Path) -> None:
    assert answer() == cli.EXIT_OK
    run = only_run(repository)

    assert judge(run) == cli.EXIT_OK

    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    assert (manifest["split"], manifest["min_top_score"]) == ("dev", 0.5)
    assert not [key for key in manifest if key.startswith("judge")]
    assert [line["id"] for line in lines(run / "answers.jsonl")] == ["q001"]
    (report,) = reports(repository)
    document = json.loads(report.read_text(encoding="utf-8"))
    assert (document["status"], document["faithfulness_mean"]) == ("tam", 1.0)


def test_a_run_and_its_report_do_not_block_resume_or_judge(repository: Path) -> None:
    assert answer() == cli.EXIT_OK
    run = only_run(repository)
    assert judge(run) == cli.EXIT_OK
    git(repository, "add", "eval")
    git(repository, "commit", "--quiet", "-m", "run")
    (run / "note.txt").write_text("x", encoding="utf-8")

    assert answer("--resume", str(run), llm=FakeLLMProvider([])) == cli.EXIT_OK


def test_a_new_judge_prompt_needs_a_copy_of_the_manifest_and_answers(
    repository: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    assert answer() == cli.EXIT_OK
    run = only_run(repository)
    assert judge(run) == cli.EXIT_OK
    before = (run / "judgements.jsonl").read_bytes()
    monkeypatch.setattr(judge_prompt, "SYSTEM_INSTRUCTION", "yeni istem")

    assert judge(run) == cli.EXIT_DATA_ERROR
    assert (run / "judgements.jsonl").read_bytes() == before
    assert "another judge" in caplog.text

    copy = run.with_name(run.name + "-rejudge")
    copy.mkdir()
    for name in ("manifest.json", "answers.jsonl"):
        shutil.copy(run / name, copy / name)
    monkeypatch.setattr(cli, "_now", lambda: cli.datetime(2027, 1, 1, tzinfo=cli.UTC))

    assert judge(copy) == cli.EXIT_OK
    old, new = lines(run / "judgements.jsonl"), lines(copy / "judgements.jsonl")
    assert old[0]["identity"]["prompt_sha256"] != new[0]["identity"]["prompt_sha256"]


@pytest.mark.parametrize("threshold", [None, "nan"])
def test_answers_need_a_threshold(repository: Path, threshold: str | None) -> None:
    assert answer(threshold=threshold) == cli.EXIT_USAGE_ERROR
    assert not (repository / "eval" / "runs").exists()


@pytest.mark.parametrize(
    "argv",
    [
        ["eval", "--config", "fixed", "--answers", "--min-top-score", "0.5"],
        ["eval", "--config", "hybrid", "--answers", "--min-top-score", "0.5"],
        ["eval", "--config", "article", "--min-top-score", "0.5"],
        ["eval", "--config", "article", "--resume", "eval/runs/x"],
    ],
)
def test_rejects_option_combinations_with_usage_error(repository: Path, argv: list[str]) -> None:
    assert cli.main(argv) == cli.EXIT_USAGE_ERROR


@pytest.mark.parametrize("path", ["src/module.py", "pyproject.toml", "eval/gold_set.jsonl"])
def test_refuses_a_tree_with_changes_outside_the_run_folders(
    repository: Path, path: str, caplog: pytest.LogCaptureFixture
) -> None:
    target = repository / path
    target.write_text(
        target.read_text(encoding="utf-8") + "\n" if target.exists() else "x\n", encoding="utf-8"
    )

    assert answer() == cli.EXIT_DATA_ERROR
    assert "tree has changes" in caplog.text
    assert not (repository / "eval" / "runs").exists()


def test_judge_refuses_a_tree_with_changes(repository: Path) -> None:
    assert answer() == cli.EXIT_OK
    (repository / "new.txt").write_text("x", encoding="utf-8")

    assert judge(only_run(repository)) == cli.EXIT_DATA_ERROR
    assert not (only_run(repository) / "judgements.jsonl").exists()


def test_judge_refuses_a_run_that_is_not_a_dev_run(
    repository: Path, caplog: pytest.LogCaptureFixture
) -> None:
    assert answer() == cli.EXIT_OK
    path = only_run(repository) / "manifest.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"dev"', '"test"'), encoding="utf-8")

    assert judge(only_run(repository)) == cli.EXIT_DATA_ERROR
    assert "only a dev run" in caplog.text
    assert not (repository / "eval" / "reports").exists()


@pytest.mark.parametrize("change", ["threshold", "source"])
def test_resume_refuses_another_threshold_or_source(repository: Path, change: str) -> None:
    assert answer() == cli.EXIT_OK
    run = only_run(repository)
    if change == "source":
        (repository / "src" / "module.py").write_text("x = 2\n", encoding="utf-8")
        git(repository, "commit", "--quiet", "-am", "change")

    threshold = "0.4" if change == "threshold" else "0.5"

    assert answer("--resume", str(run), threshold=threshold) == cli.EXIT_DATA_ERROR


def test_a_provider_fault_exits_6_and_resume_finishes_the_run(repository: Path) -> None:
    assert answer(llm=FakeLLMProvider([])) == cli.EXIT_INCOMPLETE
    run = only_run(repository)

    assert answer("--resume", str(run)) == cli.EXIT_OK

    assert [line["status"] for line in lines(run / "answers.jsonl")] == ["error", "answered"]


def test_an_incomplete_judging_exits_6_and_still_writes_the_report(repository: Path) -> None:
    assert answer() == cli.EXIT_OK

    assert judge(only_run(repository), verdicts=0) == cli.EXIT_INCOMPLETE

    (report,) = reports(repository)
    assert json.loads(report.read_text(encoding="utf-8"))["status"] == "eksik"


@pytest.mark.parametrize(
    ("argv", "variable"),
    [
        (
            ["eval", "--config", "article", "--answers", "--min-top-score", "0.5"],
            "EXEGESIS_LLM_API_KEY",
        ),
        (["judge", "--run", "eval/runs/x"], "EXEGESIS_JUDGE_API_KEY"),
    ],
)
def test_a_missing_model_key_exits_2_before_connecting(
    repository: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    argv: list[str],
    variable: str,
) -> None:
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, "postgresql://u@[::1/db")
    monkeypatch.delenv(variable, raising=False)

    assert cli.main(argv) == cli.EXIT_USAGE_ERROR
    assert f"{variable} is not set" in caplog.text
    assert "cannot connect" not in caplog.text


def test_keys_of_the_environment_reach_no_file_and_no_log(
    repository: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    marker = "KEY-MARKER-7c1d"
    monkeypatch.setenv("EXEGESIS_LLM_API_KEY", marker)
    monkeypatch.setenv("EXEGESIS_JUDGE_API_KEY", marker)

    assert answer() == cli.EXIT_OK
    assert judge(only_run(repository)) == cli.EXIT_OK

    written = [p for p in (repository / "eval").rglob("*") if p.is_file()]
    assert len(written) >= 6
    assert all(marker not in p.read_text(encoding="utf-8") for p in written)
    assert marker not in caplog.text


def test_reads_go_to_postgres_read_only_when_nothing_is_injected(
    repository: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    # A malformed URL: libpq rejects it before any connection attempt.
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, "postgresql://u@[::1/db")

    code = cli.main(
        ["eval", "--config", "article", "--answers", "--min-top-score", "0.5"],
        embedder=FakeEmbedder(),
        llm=FakeLLMProvider([]),
    )

    assert code == cli.EXIT_STORAGE_ERROR
    assert not (repository / "eval" / "runs").exists()
