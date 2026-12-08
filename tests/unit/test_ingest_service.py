"""Ingest service behaviour that needs no database."""

from collections.abc import Sequence
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import cast

import pytest

from exegesis.ingestion.models import Chunk, LawSource
from exegesis.ingestion.normalize import normalize_text, text_hash
from exegesis.ingestion.parser import ParseError
from exegesis.ingestion.ports import ChunkStore, StoredHashes
from exegesis.ingestion.service import IngestStatus, ingest_law

# Article 1 has two paragraphs, so a small chunk limit splits it.
_LAW_TEXT = (
    "İŞ KANUNU\n\n"
    "Madde 1 - (1) Birinci fıkra metni burada yer alır.\n"
    "(2) İkinci fıkra metni burada yer alır.\n"
)


@dataclass(frozen=True)
class _LawRow:
    kanun_adi: str
    resmi_gazete_tarihi: date
    kaynak_tarihi: date
    text_sha256: str
    chunk_set_hash: str
    chunk_char_limit: int


class InMemoryChunkStore:
    """A ChunkStore that keeps laws and chunks in dictionaries (ADR-0006).

    The metadata comparison imitates the PostgreSQL adapter; the integration
    tests remain the authority on what the database does.
    """

    def __init__(self) -> None:
        self.laws: dict[int, _LawRow] = {}
        self.chunks: dict[int, tuple[Chunk, ...]] = {}

    def stored_hashes(self, kanun_no: int) -> StoredHashes | None:
        row = self.laws.get(kanun_no)
        return None if row is None else StoredHashes(row.text_sha256, row.chunk_set_hash)

    def replace_law(
        self,
        source: LawSource,
        chunks: Sequence[Chunk],
        chunk_set_hash: str,
        chunk_char_limit: int,
    ) -> None:
        self.laws[source.kanun_no] = _LawRow(
            kanun_adi=source.kanun_adi,
            resmi_gazete_tarihi=source.resmi_gazete_tarihi,
            kaynak_tarihi=source.kaynak_tarihi,
            text_sha256=source.text_sha256,
            chunk_set_hash=chunk_set_hash,
            chunk_char_limit=chunk_char_limit,
        )
        self.chunks[source.kanun_no] = tuple(chunks)

    def update_law_metadata(self, source: LawSource, chunk_char_limit: int) -> bool:
        row = self.laws[source.kanun_no]
        updated = replace(
            row,
            kanun_adi=source.kanun_adi,
            resmi_gazete_tarihi=source.resmi_gazete_tarihi,
            kaynak_tarihi=source.kaynak_tarihi,
            chunk_char_limit=chunk_char_limit,
        )
        self.laws[source.kanun_no] = updated
        return updated != row


def _write_law(raw_dir: Path, text: str) -> LawSource:
    """Write the law text to ``raw_dir`` and return a manifest entry that matches it."""
    (raw_dir / "4857.txt").write_text(text, encoding="utf-8")
    return LawSource(
        kanun_no=4857,
        kanun_adi="İş Kanunu",
        resmi_gazete_tarihi=date(2003, 6, 10),
        kaynak_tarihi=date(2026, 12, 2),
        text_sha256=text_hash(normalize_text(text)),
    )


def test_writes_chunks_when_law_was_never_stored(tmp_path: Path) -> None:
    source = _write_law(tmp_path, _LAW_TEXT)
    store = InMemoryChunkStore()

    result = ingest_law(source, tmp_path, store)

    assert result.status is IngestStatus.WRITTEN
    assert [(chunk.madde_no, chunk.fikra_no) for chunk in store.chunks[4857]] == [("1", None)]
    assert store.laws[4857].text_sha256 == source.text_sha256


def test_rewrites_chunks_when_chunk_set_hash_differs(tmp_path: Path) -> None:
    source = _write_law(tmp_path, _LAW_TEXT)
    store = InMemoryChunkStore()
    ingest_law(source, tmp_path, store)

    # Same text, smaller limit: only the chunk set changes.
    result = ingest_law(source, tmp_path, store, chunk_char_limit=60)

    assert result.status is IngestStatus.WRITTEN
    assert [(chunk.madde_no, chunk.fikra_no) for chunk in store.chunks[4857]] == [
        ("1", 1),
        ("1", 2),
    ]


def test_rewrites_chunks_when_text_hash_differs(tmp_path: Path) -> None:
    store = InMemoryChunkStore()
    ingest_law(_write_law(tmp_path, _LAW_TEXT), tmp_path, store)
    chunks_before = store.chunks[4857]

    # The title line is in no chunk: only the text hash changes.
    changed = _write_law(tmp_path, _LAW_TEXT.replace("İŞ KANUNU", "İŞ KANUNU (DEĞİŞİK)"))
    result = ingest_law(changed, tmp_path, store)

    assert result.status is IngestStatus.WRITTEN
    assert store.chunks[4857] == chunks_before
    assert store.laws[4857].text_sha256 == changed.text_sha256


def test_updates_metadata_when_hashes_match_but_name_changed(tmp_path: Path) -> None:
    source = _write_law(tmp_path, _LAW_TEXT)
    store = InMemoryChunkStore()
    ingest_law(source, tmp_path, store)
    chunks_before = store.chunks[4857]

    result = ingest_law(replace(source, kanun_adi="Yeni Ad"), tmp_path, store)

    assert result.status is IngestStatus.METADATA_UPDATED
    assert store.laws[4857].kanun_adi == "Yeni Ad"
    assert store.chunks[4857] == chunks_before


def test_skips_when_hashes_and_metadata_match(tmp_path: Path) -> None:
    source = _write_law(tmp_path, _LAW_TEXT)
    store = InMemoryChunkStore()
    ingest_law(source, tmp_path, store)
    laws_before, chunks_before = dict(store.laws), dict(store.chunks)

    result = ingest_law(source, tmp_path, store)

    assert result.status is IngestStatus.SKIPPED
    assert (store.laws, store.chunks) == (laws_before, chunks_before)


def test_raises_before_touching_store_when_text_has_no_article(tmp_path: Path) -> None:
    source = _write_law(tmp_path, "İŞ KANUNU\n\nBu metinde hiç madde yok.\n")
    # Any access to the store (attribute or call) raises AttributeError and fails the test.
    store = cast(ChunkStore, object())

    with pytest.raises(ParseError, match="no article found"):
        ingest_law(source, tmp_path, store)
