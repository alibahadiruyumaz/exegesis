"""The commit and cleanliness of the working tree, recorded in eval reports."""

import logging
import subprocess
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)

UNKNOWN_COMMIT = "unknown"
_TIMEOUT_SECONDS = 30


@dataclass(frozen=True, slots=True)
class GitState:
    """``dirty`` is about tracked files only; True when git cannot tell."""

    commit: str
    dirty: bool


def read_git_state(directory: Path | None = None) -> GitState:
    """Read HEAD and the tracked changes of the repository holding ``directory``.

    ``directory`` defaults to the working directory. Without git or outside a
    repository, logs a warning and returns ``GitState(UNKNOWN_COMMIT, True)``.
    """
    try:
        commit = _git(directory, "rev-parse", "HEAD")
        changes = _git(directory, "status", "--porcelain", "--untracked-files=no")
    except (OSError, subprocess.SubprocessError) as error:
        logger.warning(
            "cannot read the git state (%s); recording commit %s as dirty",
            type(error).__name__,
            UNKNOWN_COMMIT,
        )
        return GitState(UNKNOWN_COMMIT, True)
    return GitState(commit, bool(changes))


def _git(directory: Path | None, *arguments: str) -> str:
    # A fixed argument list and no shell: nothing from outside reaches the command.
    done = subprocess.run(
        ["git", *arguments],
        cwd=directory,
        check=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=_TIMEOUT_SECONDS,
    )
    return done.stdout.strip()
