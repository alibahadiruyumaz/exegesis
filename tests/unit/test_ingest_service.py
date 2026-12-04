"""Ingest service behaviour that needs no database."""

from datetime import date
from pathlib import Path
from typing import cast

import pytest

from exegesis.ingestion.models import LawSource
from exegesis.ingestion.normalize import normalize_text, text_hash
from exegesis.ingestion.parser import ParseError
from exegesis.ingestion.ports import ChunkStore
from exegesis.ingestion.service import ingest_law


def test_raises_before_touching_store_when_text_has_no_article(tmp_path: Path) -> None:
    text = "İŞ KANUNU\n\nBu metinde hiç madde yok.\n"
    (tmp_path / "4857.txt").write_text(text, encoding="utf-8")
    source = LawSource(
        kanun_no=4857,
        kanun_adi="İş Kanunu",
        resmi_gazete_tarihi=date(2003, 6, 10),
        kaynak_tarihi=date(2026, 12, 2),
        text_sha256=text_hash(normalize_text(text)),
    )
    # Any access to the store (attribute or call) raises AttributeError and fails the test.
    store = cast(ChunkStore, object())

    with pytest.raises(ParseError, match="no article found"):
        ingest_law(source, tmp_path, store)
