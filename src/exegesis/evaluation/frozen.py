"""``eval/frozen.json``: the configuration the test split is measured with (FR-8).

It is written once, before the test run. The command line compares it with what
it is about to run and refuses any difference. The chunk set hashes are the ones
the database stores, so a row changed by hand is not noticed.
"""

import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

from exegesis.evaluation.run_store import JudgeIdentity, RunError, decode_record


@dataclass(frozen=True, slots=True)
class Frozen:
    """``src_tree`` and ``uv_lock_blob`` are git object ids: code and library versions."""

    min_top_score: float
    k: int
    retrieval_configs: tuple[str, ...]
    answer_config: str
    gold_set_sha256: str
    embedding_model: str
    embedding_revision: str
    llm_model: str
    llm_settings: dict[str, Any]
    llm_prompt_sha256: str
    judge: JudgeIdentity
    article_chunk_sets: dict[str, Any]  # kanun_no -> hash
    fixed_chunk_sets: dict[str, Any]
    src_tree: str
    uv_lock_blob: str
    created_at: str


def write_frozen(path: Path, frozen: Frozen) -> None:
    """Write the file; an existing one is never replaced."""
    text = json.dumps(asdict(frozen), ensure_ascii=False, indent=2) + "\n"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8", newline="\n") as file:
            file.write(text)
    except OSError as error:
        raise RunError(f"cannot write {path}: {error}") from error


def load_frozen(path: Path) -> Frozen:
    try:
        frozen: Frozen = decode_record(
            json.loads(path.read_text(encoding="utf-8")), Frozen, "frozen"
        )
    except (OSError, ValueError) as error:
        raise RunError(f"{path}: {error}") from error
    return frozen


def check_frozen(stored: Frozen, current: Frozen) -> None:
    """Raise ``RunError`` naming the first setting that differs; ``created_at`` may."""
    for field in fields(Frozen):
        if field.name == "created_at":
            continue
        if getattr(stored, field.name) != getattr(current, field.name):
            raise RunError(f"{field.name} differs from the frozen configuration")
