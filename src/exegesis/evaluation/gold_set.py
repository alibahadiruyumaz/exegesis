"""Loading the gold set (``eval/gold_set.jsonl``); schema: ``docs/eval/gold-set.md``."""

import json
import re
from dataclasses import dataclass, fields
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Any

_ID = re.compile(r"q[0-9]{3}")


class Split(StrEnum):
    DEV = "dev"
    TEST = "test"


class Status(StrEnum):
    DRAFT = "draft"
    VERIFIED = "verified"


@dataclass(frozen=True, slots=True)
class ExpectedArticle:
    """A place the right answer rests on; ``fikra_no`` None means the whole article."""

    kanun_no: int
    madde_no: str
    fikra_no: int | None


@dataclass(frozen=True, slots=True)
class Verification:
    status: Status
    verified_by: str | None
    verified_on: date | None
    note: str | None


@dataclass(frozen=True, slots=True)
class GoldItem:
    id: str
    question: str
    split: Split
    answerable: bool
    expected: tuple[ExpectedArticle, ...]
    reference_answer: str | None
    verification: Verification
    batch: str


class GoldSetError(ValueError):
    """The gold set cannot be read, or a line breaks the schema."""


def load_gold_set(path: Path) -> list[GoldItem]:
    """Return the questions of the gold set, in file order; blank lines are skipped.

    Raises GoldSetError if the file cannot be read or decoded, a line breaks the
    schema, or an id occurs twice.
    """
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise GoldSetError(f"{path}: cannot read file: {error}") from error

    items: dict[str, GoldItem] = {}
    # Not splitlines(): it would also split on U+2028 inside a JSON string.
    for number, line in enumerate(content.split("\n"), start=1):
        if not line.strip():
            continue
        try:
            item = _parse_line(line)
            if item.id in items:
                raise GoldSetError(f"id {item.id!r} occurs twice")
        except GoldSetError as error:
            raise GoldSetError(f"{path}, line {number}: {error}") from error
        items[item.id] = item
    return list(items.values())


def _parse_line(line: str) -> GoldItem:
    try:
        document = json.loads(line, object_pairs_hook=_unique_keys)
    except json.JSONDecodeError as error:
        raise GoldSetError(f"not valid JSON: {error}") from error
    values = _object(document, "item", GoldItem)
    item_id = _text(values["id"], "id")
    if not _ID.fullmatch(item_id):
        raise GoldSetError(f"id: expected 'q' and three digits, got {item_id!r}")
    item = GoldItem(
        id=item_id,
        question=_text(values["question"], "question"),
        split=_member(values["split"], "split", Split),
        answerable=_typed(values["answerable"], "answerable", bool),
        expected=tuple(
            _expected_article(entry) for entry in _typed(values["expected"], "expected", list)
        ),
        reference_answer=_optional_text(values["reference_answer"], "reference_answer"),
        verification=_verification(values["verification"]),
        batch=_text(values["batch"], "batch"),
    )
    _check_rules(item)
    return item


def _unique_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Build a JSON object; ``json.loads`` would silently keep the last of a repeated key."""
    values: dict[str, Any] = {}
    for key, value in pairs:
        if key in values:
            raise GoldSetError(f"duplicate key {key!r}")
        values[key] = value
    return values


def _expected_article(value: Any) -> ExpectedArticle:
    values = _object(value, "expected entry", ExpectedArticle)
    fikra_no = values["fikra_no"]
    if fikra_no is not None and _typed(fikra_no, "fikra_no", int) < 1:
        raise GoldSetError("fikra_no: must be at least 1")
    return ExpectedArticle(
        kanun_no=_typed(values["kanun_no"], "kanun_no", int),
        madde_no=_text(values["madde_no"], "madde_no"),
        fikra_no=fikra_no,
    )


def _verification(value: Any) -> Verification:
    values = _object(value, "verification", Verification)
    verified_on = values["verified_on"]
    note = values["note"]
    return Verification(
        status=_member(values["status"], "status", Status),
        verified_by=_optional_text(values["verified_by"], "verified_by"),
        verified_on=None if verified_on is None else _date(verified_on, "verified_on"),
        note=None if note is None else _typed(note, "note", str),
    )


def _check_rules(item: GoldItem) -> None:
    """The rules that involve more than one field."""
    verified = item.verification.status is Status.VERIFIED
    if item.answerable != bool(item.expected):
        raise GoldSetError("answerable must be true exactly when expected is not empty")
    if len(set(item.expected)) != len(item.expected):
        raise GoldSetError("expected: the same entry occurs twice")
    if not item.answerable and item.reference_answer is not None:
        raise GoldSetError("unanswerable question must not have a reference_answer")
    if verified and item.answerable and item.reference_answer is None:
        raise GoldSetError("verified answerable question needs a reference_answer")
    if verified and None in (item.verification.verified_by, item.verification.verified_on):
        raise GoldSetError("verified needs verified_by and verified_on")


def _object(value: Any, name: str, shape: type) -> dict[str, Any]:
    """Check that ``value`` is an object with exactly the fields of the dataclass ``shape``."""
    if not isinstance(value, dict):
        raise GoldSetError(f"{name}: expected an object")
    wanted = [field.name for field in fields(shape)]
    for key in wanted:
        if key not in value:
            raise GoldSetError(f"{name}: missing field {key!r}")
    for key in value:
        if key not in wanted:
            raise GoldSetError(f"{name}: unknown field {key!r}")
    return value


def _typed[T](value: Any, name: str, kind: type[T]) -> T:
    # Exact type: bool is a subclass of int and must not pass as a number.
    if type(value) is not kind:
        raise GoldSetError(f"{name}: expected {kind.__name__}")
    return value


def _text(value: Any, name: str) -> str:
    text = _typed(value, name, str)
    if not text.strip():
        raise GoldSetError(f"{name}: must not be empty")
    return text


def _optional_text(value: Any, name: str) -> str | None:
    return None if value is None else _text(value, name)


def _member[E: StrEnum](value: Any, name: str, kind: type[E]) -> E:
    try:
        return kind(value)
    except ValueError as error:
        allowed = ", ".join(member.value for member in kind)
        raise GoldSetError(f"{name}: expected one of {allowed}, got {value!r}") from error


def _date(value: Any, name: str) -> date:
    text = _typed(value, name, str)
    message = f"{name}: expected a date as YYYY-MM-DD, got {text!r}"
    try:
        parsed = date.fromisoformat(text)
    except ValueError as error:
        raise GoldSetError(message) from error
    # fromisoformat also accepts forms such as 20261208.
    if parsed.isoformat() != text:
        raise GoldSetError(message)
    return parsed
