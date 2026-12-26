"""``eval --answers`` and ``judge`` end to end, with fakes for the models and the index.

No database, model, network or ``.env``. Each test runs inside its own git
repository, which is what the clean tree check reads.
"""

import json
import logging
import shutil
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from fake_chunk_search import FakeChunkSearch
from fake_embedder import FakeEmbedder
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from fake_text_search import FakeTextSearch
from git_repo import git, init_repository
from search_contract import SeedChunk

from exegesis import cli
from exegesis.evaluation import judge as judge_prompt
from exegesis.generation.ports import LLMProvider

QUESTION = "mor kitaplar hangi gün sayılır"
TEST_QUESTION = "turuncu defterler hangi ay ciltlenir"
SETS = ({"4857": "1" * 64}, {"4857": "2" * 64})
TEXT = "Mor kitaplar salı günü sayılır."
ANSWER = json.dumps(
    {"answer": "Salı.", "citations": [{"kanun_no": 4857, "madde_no": "1"}], "no_source": False}
)
VERDICT = json.dumps({"claims": [{"claim": "Salı günü sayılır.", "supported": True}]})


def gold_line(item_id: str, split: str, question: str = QUESTION) -> str:
    return json.dumps(
        {
            "id": item_id,
            "question": question,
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
    gold = gold_line("q001", "dev") + "\n" + gold_line("q002", "test", TEST_QUESTION) + "\n"
    (directory / "eval" / "gold_set.jsonl").write_text(gold, encoding="utf-8")
    (directory / "uv.lock").write_text("version = 1\n", encoding="utf-8")
    git(directory, "add", "src", "eval", "uv.lock")
    git(directory, "commit", "--quiet", "-m", "content")
    monkeypatch.chdir(directory)
    monkeypatch.delenv(cli.DATABASE_URL_VARIABLE, raising=False)
    return directory


@pytest.fixture(autouse=True)
def _log_info(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)


def search() -> FakeChunkSearch:
    index = FakeChunkSearch()
    vectors = FakeEmbedder().embed([QUESTION, TEST_QUESTION])
    chunks = [SeedChunk(("1",), vector) for vector in vectors]
    index.add_law(4857, chunks, FakeEmbedder().identity)
    return index


PASSAGES = FakePassageSource({(4857, 0): TEXT, (4857, 1): TEXT})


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
        chunk_sets=SETS,
    )


def judge(run: Path, verdicts: int = 1, *options: str) -> int:
    return cli.main(
        ["judge", "--run", str(run), *options],
        embedder=FakeEmbedder(),
        judge=FakeLLMProvider([VERDICT] * verdicts),
        passages=PASSAGES,
        chunk_sets=SETS,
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


def test_judging_a_test_run_needs_confirm_test(
    repository: Path, caplog: pytest.LogCaptureFixture
) -> None:
    assert answer() == cli.EXIT_OK
    path = only_run(repository) / "manifest.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"dev"', '"test"'), encoding="utf-8")

    assert judge(only_run(repository)) == cli.EXIT_USAGE_ERROR
    assert "--confirm-test" in caplog.text
    assert not (only_run(repository) / "judgements.jsonl").exists()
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


# The test split. Everything below runs on the invented gold set of a temporary
# repository; the real test questions are never read.

TEST = ("--split", "test", "--confirm-test")


def freeze(threshold: str = "0.5") -> int:
    return cli.main(
        ["freeze", "--min-top-score", threshold], embedder=FakeEmbedder(), chunk_sets=SETS
    )


def commit_all(repository: Path) -> None:
    git(repository, "add", "--all")
    git(repository, "commit", "--quiet", "-m", "more")


@pytest.fixture
def frozen(repository: Path) -> Path:
    assert freeze() == cli.EXIT_OK
    commit_all(repository)
    return repository


def retrieval(*options: str, config: str = "article", sets: Any = SETS) -> int:
    return cli.main(
        ["eval", "--config", config, *options],
        embedder=FakeEmbedder(),
        search=search(),
        text_search=FakeTextSearch(),
        chunk_sets=sets,
    )


def ticking_clock(monkeypatch: pytest.MonkeyPatch) -> None:
    """Give every report its own second, so two of them never share a name."""
    seconds = iter(range(60))
    monkeypatch.setattr(
        cli, "_now", lambda: cli.datetime(2027, 1, 1, 0, 0, next(seconds), tzinfo=cli.UTC)
    )


def nothing_was_written(repository: Path) -> bool:
    return (
        not (repository / "eval" / "runs").exists()
        and not (repository / "eval" / "reports").exists()
    )


def test_freeze_writes_the_current_settings_and_never_overwrites(repository: Path) -> None:
    assert freeze() == cli.EXIT_OK
    path = repository / "eval" / "frozen.json"
    document = json.loads(path.read_text(encoding="utf-8"))
    assert (document["min_top_score"], document["k"]) == (0.5, 5)
    assert document["article_chunk_sets"] == SETS[0]
    assert document["fixed_chunk_sets"] == SETS[1]
    assert document["src_tree"] == git(repository, "rev-parse", "HEAD:src")
    assert document["uv_lock_blob"] == git(repository, "rev-parse", "HEAD:uv.lock")
    commit_all(repository)
    before = path.read_bytes()

    assert freeze("0.4") == cli.EXIT_DATA_ERROR
    assert path.read_bytes() == before


@pytest.mark.parametrize("reason", ["dirty-tree", "no-lock-file", "nan"])
def test_freeze_refuses(repository: Path, reason: str) -> None:
    if reason == "dirty-tree":
        (repository / "new.txt").write_text("x", encoding="utf-8")
    if reason == "no-lock-file":
        git(repository, "rm", "--quiet", "uv.lock")
        commit_all(repository)

    code = freeze("nan" if reason == "nan" else "0.5")

    assert code == (cli.EXIT_USAGE_ERROR if reason == "nan" else cli.EXIT_DATA_ERROR)
    assert not (repository / "eval" / "frozen.json").exists()


@pytest.mark.parametrize("config", ["fixed", "article", "hybrid"])
def test_a_second_test_retrieval_report_is_refused(
    frozen: Path, config: str, caplog: pytest.LogCaptureFixture
) -> None:
    assert retrieval(*TEST, config=config) == cli.EXIT_OK
    (report,) = (frozen / "eval" / "reports").glob(f"{config}-test-*.json")
    assert json.loads(report.read_text(encoding="utf-8"))["questions"] == []

    assert retrieval(*TEST, config=config) == cli.EXIT_DATA_ERROR
    assert "already" in caplog.text
    assert len(list((frozen / "eval" / "reports").glob("*.json"))) == 1


@pytest.mark.parametrize("run", [retrieval, answer])
def test_test_split_needs_confirm_test(frozen: Path, run: Callable[..., int]) -> None:
    assert run("--split", "test") == cli.EXIT_USAGE_ERROR
    assert nothing_was_written(frozen)


@pytest.mark.parametrize("run", [retrieval, answer])
def test_confirm_test_with_the_dev_split_is_a_usage_error(
    frozen: Path, run: Callable[..., int]
) -> None:
    assert run("--confirm-test") == cli.EXIT_USAGE_ERROR
    assert nothing_was_written(frozen)


@pytest.mark.parametrize(
    ("run", "option"),
    [(retrieval, "--out-dir"), (answer, "--runs-dir"), (answer, "--out-dir")],
)
def test_test_split_refuses_a_custom_folder(
    frozen: Path, run: Callable[..., int], option: str
) -> None:
    assert run(*TEST, option, "eval/reports/other") == cli.EXIT_USAGE_ERROR
    assert nothing_was_written(frozen)


@pytest.mark.parametrize("run", [retrieval, answer])
def test_test_split_refuses_without_a_frozen_file(
    repository: Path, run: Callable[..., int], caplog: pytest.LogCaptureFixture
) -> None:
    assert run(*TEST) == cli.EXIT_DATA_ERROR
    assert "frozen.json" in caplog.text
    assert nothing_was_written(repository)


@pytest.mark.parametrize("run", [retrieval, answer])
def test_test_split_refuses_an_uncommitted_frozen_file(
    repository: Path, run: Callable[..., int], caplog: pytest.LogCaptureFixture
) -> None:
    assert freeze() == cli.EXIT_OK

    assert run(*TEST) == cli.EXIT_DATA_ERROR
    assert "tree has changes" in caplog.text
    assert nothing_was_written(repository)


def test_test_split_refuses_another_index(frozen: Path, caplog: pytest.LogCaptureFixture) -> None:
    changed = ({"4857": "0" * 64}, SETS[1])

    assert retrieval(*TEST, sets=changed) == cli.EXIT_DATA_ERROR
    assert "article_chunk_sets differs" in caplog.text
    assert nothing_was_written(frozen)


def test_test_split_refuses_changed_source(frozen: Path, caplog: pytest.LogCaptureFixture) -> None:
    (frozen / "src" / "module.py").write_text("x = 2\n", encoding="utf-8")
    commit_all(frozen)

    assert answer(*TEST) == cli.EXIT_DATA_ERROR
    assert "src_tree differs" in caplog.text
    assert nothing_was_written(frozen)


def test_test_split_refuses_another_threshold(
    frozen: Path, caplog: pytest.LogCaptureFixture
) -> None:
    assert answer(*TEST, threshold="0.4") == cli.EXIT_DATA_ERROR
    assert "min_top_score differs" in caplog.text
    assert nothing_was_written(frozen)


def test_a_test_run_asks_and_judges_the_test_question_only(frozen: Path) -> None:
    assert answer(*TEST) == cli.EXIT_OK
    run = only_run(frozen)

    assert judge(run, 1, "--confirm-test") == cli.EXIT_OK

    assert run.name.startswith("article-test-")
    assert [line["id"] for line in lines(run / "answers.jsonl")] == ["q002"]
    (report,) = reports(frozen)
    assert report.name.startswith("answers-article-test-")


def test_a_second_test_answer_run_is_refused(
    frozen: Path, caplog: pytest.LogCaptureFixture
) -> None:
    assert answer(*TEST) == cli.EXIT_OK

    assert answer(*TEST, llm=FakeLLMProvider([])) == cli.EXIT_DATA_ERROR
    assert "--resume" in caplog.text
    only_run(frozen)


def test_a_test_run_can_be_resumed(frozen: Path) -> None:
    assert answer(*TEST, llm=FakeLLMProvider([])) == cli.EXIT_INCOMPLETE
    run = only_run(frozen)

    assert answer(*TEST, "--resume", str(run)) == cli.EXIT_OK

    assert [line["status"] for line in lines(run / "answers.jsonl")] == ["error", "answered"]


def test_a_dev_run_cannot_be_resumed_as_a_test_run(
    frozen: Path, caplog: pytest.LogCaptureFixture
) -> None:
    assert answer(llm=FakeLLMProvider([])) == cli.EXIT_INCOMPLETE
    run = only_run(frozen)
    before = (run / "answers.jsonl").read_bytes()

    assert answer(*TEST, "--resume", str(run)) == cli.EXIT_DATA_ERROR
    assert "split differs" in caplog.text
    assert (run / "answers.jsonl").read_bytes() == before


def test_an_incomplete_test_judging_can_be_repeated_until_a_report_is_complete(
    frozen: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    ticking_clock(monkeypatch)
    assert answer(*TEST) == cli.EXIT_OK
    run = only_run(frozen)

    assert judge(run, 0, "--confirm-test") == cli.EXIT_INCOMPLETE
    assert judge(run, 1, "--confirm-test") == cli.EXIT_OK
    assert judge(run, 0, "--confirm-test") == cli.EXIT_DATA_ERROR

    assert "already" in caplog.text
    assert len(reports(frozen)) == 2


def test_judging_a_test_run_refuses_a_custom_out_dir(frozen: Path) -> None:
    assert answer(*TEST) == cli.EXIT_OK

    code = judge(only_run(frozen), 1, "--confirm-test", "--out-dir", "eval/reports/other")

    assert code == cli.EXIT_USAGE_ERROR
    assert not (only_run(frozen) / "judgements.jsonl").exists()


def test_judging_a_test_run_refuses_another_judge_prompt(
    frozen: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    assert answer(*TEST) == cli.EXIT_OK
    monkeypatch.setattr(judge_prompt, "SYSTEM_INSTRUCTION", "yeni istem")

    assert judge(only_run(frozen), 1, "--confirm-test") == cli.EXIT_DATA_ERROR
    assert "judge differs" in caplog.text
    assert not (only_run(frozen) / "judgements.jsonl").exists()


def test_confirm_test_when_judging_a_dev_run_is_a_usage_error(repository: Path) -> None:
    assert answer() == cli.EXIT_OK

    assert judge(only_run(repository), 1, "--confirm-test") == cli.EXIT_USAGE_ERROR
    assert not (only_run(repository) / "judgements.jsonl").exists()


def test_test_questions_reach_no_log(frozen: Path, caplog: pytest.LogCaptureFixture) -> None:
    assert retrieval(*TEST) == cli.EXIT_OK
    assert answer(*TEST) == cli.EXIT_OK
    assert judge(only_run(frozen), 1, "--confirm-test") == cli.EXIT_OK

    assert TEST_QUESTION not in caplog.text


def test_an_unreadable_earlier_test_report_blocks_judging(
    frozen: Path, caplog: pytest.LogCaptureFixture
) -> None:
    assert answer(*TEST) == cli.EXIT_OK
    (frozen / "eval" / "reports").mkdir()
    (frozen / "eval" / "reports" / "answers-article-test-x.json").write_text("{", encoding="utf-8")

    assert judge(only_run(frozen), 1, "--confirm-test") == cli.EXIT_DATA_ERROR

    assert "cannot read the earlier test report" in caplog.text
    assert not (only_run(frozen) / "judgements.jsonl").exists()
