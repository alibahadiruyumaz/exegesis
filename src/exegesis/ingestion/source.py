"""Reading the source manifest and law texts from disk."""

import json
import re
from datetime import date
from pathlib import Path
from typing import Any

from exegesis.ingestion.models import LawSource
from exegesis.ingestion.normalize import normalize_text, text_hash

_SHA256 = re.compile(r"^[0-9a-f]{64}$")


class SourceError(ValueError):
    """The manifest or a law text is missing, malformed or does not match."""


def read_law_text(path: Path) -> str:
    """Read a UTF-8 law text, dropping a byte order mark; line ends become LF."""
    return path.read_text(encoding="utf-8-sig")


def load_manifest(path: Path) -> list[LawSource]:
    """Return the laws listed in the manifest, in file order.

    Raises SourceError if the file cannot be read or decoded, is not valid JSON,
    a field is missing or has the wrong form, or a law number occurs twice.
    """
    try:
        document = json.loads(_read_text(path, "utf-8"))
    except json.JSONDecodeError as error:
        raise SourceError(f"{path}: not valid JSON: {error}") from error
    if not isinstance(document, dict) or not isinstance(document.get("sources"), list):
        raise SourceError(f"{path}: expected an object with a 'sources' list")

    sources = [_law_source(entry, index) for index, entry in enumerate(document["sources"])]
    numbers = [source.kanun_no for source in sources]
    if len(numbers) != len(set(numbers)):
        raise SourceError(f"{path}: a kanun_no occurs twice")
    return sources


def read_verified_text(source: LawSource, raw_dir: Path) -> str:
    """Read ``<raw_dir>/<kanun_no>.txt`` and check it against the manifest hash.

    Raises SourceError if the file cannot be read or decoded, or if the hash of
    the normalized text differs from ``source.text_sha256``.
    """
    path = raw_dir / f"{source.kanun_no}.txt"
    text = _read_text(path, "utf-8-sig")
    actual = text_hash(normalize_text(text))
    if actual != source.text_sha256:
        raise SourceError(
            f"{path}: text hash {actual} does not match manifest {source.text_sha256}"
        )
    return text


def _read_text(path: Path, encoding: str) -> str:
    """Read a text file; a missing, unreadable or wrongly encoded file is a SourceError.

    The original error stays attached as the cause (``raise ... from``).
    """
    try:
        return path.read_text(encoding=encoding)
    except OSError as error:
        raise SourceError(f"{path}: cannot read file: {error}") from error
    except UnicodeDecodeError as error:
        raise SourceError(f"{path}: not valid {encoding}: {error}") from error


def _law_source(entry: Any, index: int) -> LawSource:
    if not isinstance(entry, dict):
        raise SourceError(f"sources[{index}]: expected an object")
    kanun_no = _field(entry, index, "kanun_no", int)
    if isinstance(kanun_no, bool):
        raise SourceError(f"sources[{index}].kanun_no: expected an integer")
    text_sha256 = _field(entry, index, "text_sha256", str)
    if not _SHA256.match(text_sha256):
        raise SourceError(f"sources[{index}].text_sha256: expected 64 lowercase hex digits")
    return LawSource(
        kanun_no=kanun_no,
        kanun_adi=_field(entry, index, "kanun_adi", str),
        resmi_gazete_tarihi=_date_field(entry, index, "resmi_gazete_tarihi"),
        kaynak_tarihi=_date_field(entry, index, "indirme_tarihi"),
        text_sha256=text_sha256,
    )


def _field[T](entry: dict[str, Any], index: int, name: str, kind: type[T]) -> T:
    if name not in entry:
        raise SourceError(f"sources[{index}]: missing field '{name}'")
    value = entry[name]
    if not isinstance(value, kind):
        raise SourceError(f"sources[{index}].{name}: expected {kind.__name__}")
    return value


def _date_field(entry: dict[str, Any], index: int, name: str) -> date:
    value = _field(entry, index, name, str)
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise SourceError(f"sources[{index}].{name}: not an ISO date: {value!r}") from error
