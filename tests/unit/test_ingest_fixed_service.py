"""Fixed-size ingest service behaviour that needs no database.

The fake store implements the real ``FixedChunkStore`` port; tests check what it
holds afterwards (ADR-0006).
"""

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from fake_fixed_chunk_store import FakeFixedChunkStore

from exegesis.ingestion.fixed_chunker import (
    FIXED_CHUNK_OVERLAP,
    FIXED_CHUNK_SIZE,
    FixedChunk,
    chunk_fixed,
    fixed_chunk_set_hash,
)
from exegesis.ingestion.models import LawSource
from exegesis.ingestion.normalize import normalize_text, text_hash
from exegesis.ingestion.parser import parse_articles
from exegesis.ingestion.ports import StoredFixedState
from exegesis.ingestion.service import IngestStatus, ingest_fixed_law
from exegesis.ingestion.source import SourceError, read_verified_text

LAW = 4857
SHORT_TEXT = "ÖRNEK KANUN\nMadde 1 - Kısa madde metni.\n"


def long_text(word: str = "kelime") -> str:
    """Three articles of about 700 characters: more than one window of 1000."""
    articles = [f"Madde {n} - " + " ".join([word] * 100) for n in (1, 2, 3)]
    return "ÖRNEK KANUN\n" + "\n".join(articles) + "\n"


def write_law(raw_dir: Path, text: str) -> LawSource:
    (raw_dir / f"{LAW}.txt").write_text(text, encoding="utf-8")
    return LawSource(
        kanun_no=LAW,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
        kaynak_tarihi=date(2026, 12, 2),
        text_sha256=text_hash(normalize_text(text)),
    )


def default_chunks(source: LawSource, raw_dir: Path) -> list[FixedChunk]:
    """What ``chunk_fixed`` gives, with its own defaults, for the stored text."""
    articles = parse_articles(
        read_verified_text(source, raw_dir),
        kanun_no=source.kanun_no,
        kanun_adi=source.kanun_adi,
        resmi_gazete_tarihi=source.resmi_gazete_tarihi,
    )
    return chunk_fixed(articles)


def test_writes_fixed_chunks_when_nothing_is_stored(tmp_path: Path) -> None:
    source = write_law(tmp_path, long_text())
    store = FakeFixedChunkStore()

    result = ingest_fixed_law(source, tmp_path, store)

    expected = default_chunks(source, tmp_path)
    assert len(expected) > 1
    assert result.status is IngestStatus.WRITTEN
    assert result.chunks == len(expected)
    assert store.stored_chunks(LAW) == expected


def test_skips_fixed_chunks_when_state_is_unchanged(tmp_path: Path) -> None:
    source = write_law(tmp_path, long_text())
    store = FakeFixedChunkStore()
    ingest_fixed_law(source, tmp_path, store)
    chunks_before, state_before = store.stored_chunks(LAW), store.stored_fixed_state(LAW)

    result = ingest_fixed_law(source, tmp_path, store)

    assert result.status is IngestStatus.SKIPPED
    assert store.stored_chunks(LAW) == chunks_before
    assert store.stored_fixed_state(LAW) == state_before


def seed_with_other_state(
    tmp_path: Path, **changes: int | str
) -> tuple[LawSource, FakeFixedChunkStore]:
    """Store the right chunks of a one-window text, with a state that differs in one field."""
    source = write_law(tmp_path, SHORT_TEXT)
    chunks = default_chunks(source, tmp_path)
    assert len(chunks) == 1, "a short text is one window, so boundaries cannot differ"
    state = StoredFixedState(
        chunk_set_hash=fixed_chunk_set_hash(chunks),
        size=FIXED_CHUNK_SIZE,
        overlap=FIXED_CHUNK_OVERLAP,
        embedding_model=None,
        embedding_revision=None,
    )
    store = FakeFixedChunkStore()
    store.replace_fixed_chunks(LAW, chunks, replace(state, **changes))
    return source, store


def test_rewrites_fixed_chunks_when_only_the_stored_size_differs(tmp_path: Path) -> None:
    source, store = seed_with_other_state(tmp_path, size=FIXED_CHUNK_SIZE + 1)

    result = ingest_fixed_law(source, tmp_path, store)

    assert result.status is IngestStatus.WRITTEN
    state = store.stored_fixed_state(LAW)
    assert state is not None and state.size == FIXED_CHUNK_SIZE


def test_rewrites_fixed_chunks_when_only_the_stored_overlap_differs(tmp_path: Path) -> None:
    source, store = seed_with_other_state(tmp_path, overlap=FIXED_CHUNK_OVERLAP + 1)

    result = ingest_fixed_law(source, tmp_path, store)

    assert result.status is IngestStatus.WRITTEN
    state = store.stored_fixed_state(LAW)
    assert state is not None and state.overlap == FIXED_CHUNK_OVERLAP


def test_rewrites_fixed_chunks_when_the_text_changed(tmp_path: Path) -> None:
    store = FakeFixedChunkStore()
    ingest_fixed_law(write_law(tmp_path, long_text("kelime")), tmp_path, store)
    before = store.stored_chunks(LAW)
    # "sözcük" has as many characters as "kelime": the boundaries stay, only the text moves.
    changed = write_law(tmp_path, long_text("sözcük"))

    result = ingest_fixed_law(changed, tmp_path, store)

    after = store.stored_chunks(LAW)
    assert [(c.start, c.end, c.articles) for c in after] == [
        (c.start, c.end, c.articles) for c in before
    ]
    assert [c.metin_hash for c in after] != [c.metin_hash for c in before]
    assert result.status is IngestStatus.WRITTEN
    assert after == default_chunks(changed, tmp_path)


def test_fixed_state_has_no_embedding_identity_yet(tmp_path: Path) -> None:
    store = FakeFixedChunkStore()

    ingest_fixed_law(write_law(tmp_path, SHORT_TEXT), tmp_path, store)

    state = store.stored_fixed_state(LAW)
    assert state is not None
    assert (state.embedding_model, state.embedding_revision) == (None, None)


def test_fixed_state_uses_the_chunker_defaults(tmp_path: Path) -> None:
    store = FakeFixedChunkStore()

    ingest_fixed_law(write_law(tmp_path, SHORT_TEXT), tmp_path, store)

    state = store.stored_fixed_state(LAW)
    assert state is not None
    assert (state.size, state.overlap) == (FIXED_CHUNK_SIZE, FIXED_CHUNK_OVERLAP)


def test_fixed_ingest_rejects_text_that_does_not_match_the_manifest_hash(tmp_path: Path) -> None:
    source = replace(write_law(tmp_path, SHORT_TEXT), text_sha256="0" * 64)
    store = FakeFixedChunkStore()

    with pytest.raises(SourceError, match="does not match manifest"):
        ingest_fixed_law(source, tmp_path, store)

    assert store.stored_fixed_state(LAW) is None
