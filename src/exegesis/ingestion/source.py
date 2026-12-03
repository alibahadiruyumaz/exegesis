"""Reading source files from disk."""

from pathlib import Path


def read_law_text(path: Path) -> str:
    """Read a UTF-8 law text, dropping a byte order mark; line ends become LF."""
    return path.read_text(encoding="utf-8-sig")
