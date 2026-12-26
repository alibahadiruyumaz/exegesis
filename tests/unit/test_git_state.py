"""``read_git_state`` against real repositories made in a temporary folder."""

import logging
from pathlib import Path

import pytest
from git_repo import git, init_repository

from exegesis.infrastructure.git_state import (
    UNKNOWN_COMMIT,
    GitState,
    RunState,
    read_git_state,
    read_object_id,
    read_run_state,
)


@pytest.fixture
def repository(tmp_path: Path) -> Path:
    directory = tmp_path / "repository"
    init_repository(directory)
    return directory


def test_clean_repository_gives_the_head_commit(repository: Path) -> None:
    head = git(repository, "rev-parse", "HEAD")

    assert read_git_state(repository) == GitState(commit=head, dirty=False)


def test_changed_tracked_file_makes_the_tree_dirty(repository: Path) -> None:
    (repository / "tracked.txt").write_text("two\n", encoding="utf-8")

    assert read_git_state(repository).dirty is True


def test_untracked_file_does_not_make_the_tree_dirty(repository: Path) -> None:
    (repository / "report.json").write_text("{}\n", encoding="utf-8")

    assert read_git_state(repository).dirty is False


def test_outside_a_repository_is_unknown_and_dirty_with_a_warning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))

    assert read_git_state(tmp_path) == GitState(commit="unknown", dirty=True)
    assert [record.levelno for record in caplog.records] == [logging.WARNING]


def test_without_git_is_unknown_and_dirty_with_a_warning(
    repository: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("PATH", str(repository))

    assert read_git_state(repository) == GitState(commit="unknown", dirty=True)
    assert [record.levelno for record in caplog.records] == [logging.WARNING]


@pytest.fixture
def source_repository(tmp_path: Path) -> Path:
    directory = tmp_path / "with-source"
    init_repository(directory)
    (directory / "src").mkdir()
    (directory / "src" / "module.py").write_text("x = 1\n", encoding="utf-8")
    git(directory, "add", "src")
    git(directory, "commit", "--quiet", "-m", "source")
    return directory


def test_run_state_of_a_clean_tree_carries_the_source_tree_hash(source_repository: Path) -> None:
    state = read_run_state(source_repository)

    assert state == RunState(
        commit=git(source_repository, "rev-parse", "HEAD"),
        clean=True,
        src_tree=git(source_repository, "rev-parse", "HEAD:src"),
    )


@pytest.mark.parametrize("path", ["tracked.txt", "new.txt", "src/new.py", "eval/gold.jsonl"])
def test_run_state_is_unclean_for_any_change_outside_runs_and_reports(
    source_repository: Path, path: str
) -> None:
    target = source_repository / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("changed\n", encoding="utf-8")

    assert read_run_state(source_repository).clean is False


@pytest.mark.parametrize("path", ["eval/runs/r1/answers.jsonl", "eval/reports/report.json"])
def test_run_outputs_do_not_make_the_tree_unclean(source_repository: Path, path: str) -> None:
    target = source_repository / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("{}\n", encoding="utf-8")
    assert read_run_state(source_repository).clean is True

    git(source_repository, "add", path)

    assert read_run_state(source_repository).clean is True


def test_run_state_without_a_source_folder_is_unclean(repository: Path) -> None:
    assert read_run_state(repository).clean is False


def test_object_id_of_a_committed_path(source_repository: Path) -> None:
    expected = git(source_repository, "rev-parse", "HEAD:tracked.txt")

    assert read_object_id("HEAD:tracked.txt", source_repository) == expected


def test_object_id_is_unknown_for_a_path_git_does_not_hold(source_repository: Path) -> None:
    assert read_object_id("HEAD:uv.lock", source_repository) == UNKNOWN_COMMIT
