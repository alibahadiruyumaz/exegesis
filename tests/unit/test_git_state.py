"""``read_git_state`` against real repositories made in a temporary folder."""

import logging
from pathlib import Path

import pytest
from git_repo import git, init_repository

from exegesis.infrastructure.git_state import GitState, read_git_state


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
