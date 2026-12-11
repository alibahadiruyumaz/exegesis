"""Real throwaway git repositories for the tests that read the commit and tree state.

This module has no ``test_`` functions, so pytest never collects it.
"""

import subprocess
from pathlib import Path

_OPTIONS = (
    "-c",
    "user.name=t",
    "-c",
    "user.email=t@example.invalid",
    "-c",
    "commit.gpgsign=false",
)


def git(directory: Path, *arguments: str) -> str:
    done = subprocess.run(
        ["git", *_OPTIONS, *arguments], cwd=directory, check=True, capture_output=True, text=True
    )
    return done.stdout.strip()


def init_repository(directory: Path) -> str:
    """Create a clean repository with one tracked file; return the full HEAD hash."""
    directory.mkdir()
    git(directory, "init", "--quiet")
    (directory / "tracked.txt").write_text("one\n", encoding="utf-8")
    git(directory, "add", "tracked.txt")
    git(directory, "commit", "--quiet", "-m", "first")
    return git(directory, "rev-parse", "HEAD")
