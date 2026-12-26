"""The files of one answer run (``eval/runs/<id>/``), read and written strictly.

``manifest.json`` says how the answers were made. ``answers.jsonl`` and
``judgements.jsonl`` get one line per question and attempt, as soon as it ends, so
a stopped run keeps what it has. The judge's identity is kept with each judgement,
not in the manifest: a copy of the manifest and the answers can be judged again.
"""

import json
import os
from dataclasses import asdict, dataclass, fields, is_dataclass
from pathlib import Path
from types import NoneType, UnionType
from typing import Any, get_args, get_origin, get_type_hints

from exegesis.evaluation.judge import Claim

MANIFEST_FILE = "manifest.json"
ANSWERS_FILE = "answers.jsonl"
JUDGEMENTS_FILE = "judgements.jsonl"

# Manifest fields that may differ on resume: committing run files moves HEAD.
_FREE_ON_RESUME = frozenset({"commit", "created_at"})


class RunError(RuntimeError):
    """A run folder cannot be read or written, or does not fit what is asked of it."""


@dataclass(frozen=True, slots=True)
class Manifest:
    split: str
    config: str
    k: int
    min_top_score: float
    gold_set_sha256: str
    commit: str
    src_tree: str
    embedding_model: str
    embedding_revision: str
    llm_model: str
    llm_settings: dict[str, Any]
    llm_prompt_sha256: str
    created_at: str


@dataclass(frozen=True, slots=True)
class ArticleRef:
    kanun_no: int
    madde_no: str


@dataclass(frozen=True, slots=True)
class PassageRef:
    """A retrieved chunk: where it is and the hash of its text, never the text."""

    kanun_no: int
    sira: int
    madde_nolar: tuple[str, ...]
    score: float
    text_sha256: str


@dataclass(frozen=True, slots=True)
class AnswerRecord:
    """One attempt at one question. ``status`` is one of ``answer_eval``'s statuses."""

    id: str
    attempt: int
    status: str
    refusal_reason: str | None
    answer: str
    citations: tuple[ArticleRef, ...]
    raw_replies: tuple[str, ...]
    passages: tuple[PassageRef, ...]
    input_tokens: int
    output_tokens: int
    calls: int
    seconds: float
    error_kind: str | None


@dataclass(frozen=True, slots=True)
class JudgeIdentity:
    model: str
    settings: dict[str, Any]
    prompt_sha256: str


@dataclass(frozen=True, slots=True)
class JudgementRecord:
    """One attempt at judging one answer; ``claims`` is empty when it failed."""

    id: str
    attempt: int
    claims: tuple[Claim, ...]
    identity: JudgeIdentity
    input_tokens: int
    output_tokens: int
    seconds: float
    error_kind: str | None


def create_run(folder: Path, manifest: Manifest) -> None:
    """Make a new run folder; an existing one is never reused."""
    try:
        folder.mkdir(parents=True, exist_ok=False)
        with (folder / MANIFEST_FILE).open("x", encoding="utf-8", newline="\n") as file:
            file.write(json.dumps(asdict(manifest), ensure_ascii=False, indent=2) + "\n")
    except OSError as error:
        raise RunError(f"cannot create the run folder {folder}: {error}") from error


def load_run_manifest(folder: Path) -> Manifest:
    path = folder / MANIFEST_FILE
    try:
        manifest: Manifest = decode_record(
            json.loads(path.read_text(encoding="utf-8")), Manifest, "manifest"
        )
        return manifest
    except (OSError, ValueError) as error:
        raise RunError(f"{path}: {error}") from error


def check_resumable(stored: Manifest, current: Manifest) -> None:
    """Raise ``RunError`` naming the first setting that differs."""
    for field in fields(Manifest):
        if field.name in _FREE_ON_RESUME:
            continue
        if getattr(stored, field.name) != getattr(current, field.name):
            raise RunError(f"cannot resume: {field.name} differs from the run's manifest")


def append_answer(folder: Path, record: AnswerRecord) -> None:
    _append(folder / ANSWERS_FILE, record)


def append_judgement(folder: Path, record: JudgementRecord) -> None:
    _append(folder / JUDGEMENTS_FILE, record)


def load_answers(folder: Path) -> list[AnswerRecord]:
    return _load(folder / ANSWERS_FILE, AnswerRecord)


def load_judgements(folder: Path) -> list[JudgementRecord]:
    return _load(folder / JUDGEMENTS_FILE, JudgementRecord)


def _append(path: Path, record: AnswerRecord | JudgementRecord) -> None:
    line = json.dumps(asdict(record), ensure_ascii=False) + "\n"
    try:
        with path.open("a", encoding="utf-8", newline="\n") as file:
            file.write(line)
            file.flush()
            os.fsync(file.fileno())
    except OSError as error:
        raise RunError(f"cannot write {path}: {error}") from error


def _load[T](path: Path, kind: type[T]) -> list[T]:
    """Read one record per line; a missing file holds none."""
    try:
        if not path.exists():
            return []
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise RunError(f"cannot read {path}: {error}") from error
    records: list[T] = []
    # Not splitlines(): it would also split on U+2028 inside a JSON string.
    for number, line in enumerate(content.split("\n"), start=1):
        if not line.strip():
            continue
        try:
            records.append(decode_record(json.loads(line), kind, "record"))
        except ValueError as error:
            raise RunError(f"{path}, line {number}: {error}") from error
    return records


def decode_record(value: Any, hint: Any, name: str) -> Any:
    """Turn parsed JSON into ``hint``, checking every type; ``ValueError`` if it differs."""
    if is_dataclass(hint):
        return _decode_object(value, hint, name)
    origin = get_origin(hint)
    if origin is tuple and isinstance(value, list):
        item_hint = get_args(hint)[0]
        return tuple(decode_record(item, item_hint, name) for item in value)
    if origin is UnionType:  # only "X | None" is used
        if value is None:
            return None
        inner = next(arg for arg in get_args(hint) if arg is not NoneType)
        return decode_record(value, inner, name)
    if hint is float and type(value) is int:
        return float(value)
    # Exact type: bool is a subclass of int and must not pass as a number.
    if type(value) is (origin or hint):
        return value
    raise ValueError(f"{name}: unexpected type {type(value).__name__}")


def _decode_object(value: Any, kind: Any, name: str) -> Any:
    hints = get_type_hints(kind)
    if not isinstance(value, dict) or set(value) != set(hints):
        raise ValueError(f"{name}: expected an object with exactly {sorted(hints)}")
    return kind(**{key: decode_record(value[key], hint, key) for key, hint in hints.items()})
