"""Fixed-size ingest service behaviour that needs no database.

The fake store implements the real ``FixedChunkStore`` port and ``FakeEmbedder`` the
real ``Embedder`` port; tests check what the store holds afterwards (ADR-0006). The
failing or odd embedders in tests/embedder_doubles.py only return or raise.
"""

import math
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from embedder_doubles import FailingEmbedder, FixedVectorsEmbedder, IdentifiedEmbedder
from fake_embedder import FakeEmbedder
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
from exegesis.ingestion.ports import (
    EMBEDDING_DIMENSION,
    EmbeddedChunk,
    EmbeddingError,
    StoredFixedState,
)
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

    result = ingest_fixed_law(source, tmp_path, store, FakeEmbedder())

    expected = default_chunks(source, tmp_path)
    assert len(expected) > 1
    assert result.status is IngestStatus.WRITTEN
    assert result.chunks == len(expected)
    assert store.stored_chunks(LAW) == expected


def test_skips_fixed_chunks_when_state_is_unchanged(tmp_path: Path) -> None:
    source = write_law(tmp_path, long_text())
    store = FakeFixedChunkStore()
    ingest_fixed_law(source, tmp_path, store, FakeEmbedder())
    chunks_before, state_before = store.stored_chunks(LAW), store.stored_fixed_state(LAW)

    result = ingest_fixed_law(source, tmp_path, store, FakeEmbedder())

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
    identity = FakeEmbedder().identity
    state = StoredFixedState(
        chunk_set_hash=fixed_chunk_set_hash(chunks),
        size=FIXED_CHUNK_SIZE,
        overlap=FIXED_CHUNK_OVERLAP,
        embedding_model=identity.model,
        embedding_revision=identity.revision,
    )
    vectors = FakeEmbedder().embed([c.metin for c in chunks])
    store = FakeFixedChunkStore()
    store.replace_fixed_chunks(
        LAW,
        [EmbeddedChunk(c, v) for c, v in zip(chunks, vectors, strict=True)],
        replace(state, **changes),
    )
    return source, store


def test_rewrites_fixed_chunks_when_only_the_stored_size_differs(tmp_path: Path) -> None:
    source, store = seed_with_other_state(tmp_path, size=FIXED_CHUNK_SIZE + 1)

    result = ingest_fixed_law(source, tmp_path, store, FakeEmbedder())

    assert result.status is IngestStatus.WRITTEN
    state = store.stored_fixed_state(LAW)
    assert state is not None and state.size == FIXED_CHUNK_SIZE


def test_rewrites_fixed_chunks_when_only_the_stored_overlap_differs(tmp_path: Path) -> None:
    source, store = seed_with_other_state(tmp_path, overlap=FIXED_CHUNK_OVERLAP + 1)

    result = ingest_fixed_law(source, tmp_path, store, FakeEmbedder())

    assert result.status is IngestStatus.WRITTEN
    state = store.stored_fixed_state(LAW)
    assert state is not None and state.overlap == FIXED_CHUNK_OVERLAP


def test_rewrites_fixed_chunks_when_the_text_changed(tmp_path: Path) -> None:
    store = FakeFixedChunkStore()
    ingest_fixed_law(write_law(tmp_path, long_text("kelime")), tmp_path, store, FakeEmbedder())
    before = store.stored_chunks(LAW)
    # "sözcük" has as many characters as "kelime": the boundaries stay, only the text moves.
    changed = write_law(tmp_path, long_text("sözcük"))

    result = ingest_fixed_law(changed, tmp_path, store, FakeEmbedder())

    after = store.stored_chunks(LAW)
    assert [(c.start, c.end, c.articles) for c in after] == [
        (c.start, c.end, c.articles) for c in before
    ]
    assert [c.metin_hash for c in after] != [c.metin_hash for c in before]
    assert result.status is IngestStatus.WRITTEN
    assert after == default_chunks(changed, tmp_path)


def test_fixed_state_carries_the_embedder_identity(tmp_path: Path) -> None:
    store = FakeFixedChunkStore()
    embedder = FakeEmbedder()

    ingest_fixed_law(write_law(tmp_path, SHORT_TEXT), tmp_path, store, embedder)

    state = store.stored_fixed_state(LAW)
    assert state is not None
    assert (state.embedding_model, state.embedding_revision) == (
        embedder.identity.model,
        embedder.identity.revision,
    )


def test_fixed_state_uses_the_chunker_defaults(tmp_path: Path) -> None:
    store = FakeFixedChunkStore()

    ingest_fixed_law(write_law(tmp_path, SHORT_TEXT), tmp_path, store, FakeEmbedder())

    state = store.stored_fixed_state(LAW)
    assert state is not None
    assert (state.size, state.overlap) == (FIXED_CHUNK_SIZE, FIXED_CHUNK_OVERLAP)


def test_fixed_ingest_rejects_text_that_does_not_match_the_manifest_hash(tmp_path: Path) -> None:
    source = replace(write_law(tmp_path, SHORT_TEXT), text_sha256="0" * 64)
    store = FakeFixedChunkStore()

    with pytest.raises(SourceError, match="does not match manifest"):
        ingest_fixed_law(source, tmp_path, store, FakeEmbedder())

    assert store.stored_fixed_state(LAW) is None


# Embedding


def test_stores_the_embedding_of_every_chunk_text_in_order(tmp_path: Path) -> None:
    # One word per article: with the same word everywhere every chunk gets the same fake vector.
    words = ("kelime", "sözcük", "harfle")
    articles = [f"Madde {n} - " + " ".join([word] * 100) for n, word in enumerate(words, 1)]
    source = write_law(tmp_path, "ÖRNEK KANUN\n" + "\n".join(articles) + "\n")
    store = FakeFixedChunkStore()
    embedder = FakeEmbedder()

    ingest_fixed_law(source, tmp_path, store, embedder)

    chunks = store.stored_chunks(LAW)
    vectors = store.stored_embeddings(LAW)
    assert len(chunks) > 1
    assert len(set(vectors)) == len(vectors), "different texts must give different vectors"
    assert vectors == embedder.embed([chunk.metin for chunk in chunks])


def test_skips_without_calling_the_embedder_when_state_is_unchanged(tmp_path: Path) -> None:
    source = write_law(tmp_path, long_text())
    store = FakeFixedChunkStore()
    ingest_fixed_law(source, tmp_path, store, FakeEmbedder())

    result = ingest_fixed_law(source, tmp_path, store, FailingEmbedder())

    assert result.status is IngestStatus.SKIPPED


def test_rewrites_when_the_embedding_revision_changed(tmp_path: Path) -> None:
    source = write_law(tmp_path, long_text())
    store = FakeFixedChunkStore()
    ingest_fixed_law(source, tmp_path, store, IdentifiedEmbedder(revision="1"))

    result = ingest_fixed_law(source, tmp_path, store, IdentifiedEmbedder(revision="2"))

    assert result.status is IngestStatus.WRITTEN
    state = store.stored_fixed_state(LAW)
    assert state is not None and state.embedding_revision == "2"


def test_rewrites_when_the_embedding_model_changed(tmp_path: Path) -> None:
    source = write_law(tmp_path, long_text())
    store = FakeFixedChunkStore()
    ingest_fixed_law(source, tmp_path, store, IdentifiedEmbedder(model="model-a"))

    result = ingest_fixed_law(source, tmp_path, store, IdentifiedEmbedder(model="model-b"))

    assert result.status is IngestStatus.WRITTEN
    state = store.stored_fixed_state(LAW)
    assert state is not None and state.embedding_model == "model-b"


def test_embedding_failure_leaves_the_stored_chunks_untouched(tmp_path: Path) -> None:
    store = FakeFixedChunkStore()
    ingest_fixed_law(write_law(tmp_path, long_text("kelime")), tmp_path, store, FakeEmbedder())
    chunks, vectors = store.stored_chunks(LAW), store.stored_embeddings(LAW)
    state = store.stored_fixed_state(LAW)
    changed = write_law(tmp_path, long_text("sözcük"))

    with pytest.raises(EmbeddingError, match="not available"):
        ingest_fixed_law(changed, tmp_path, store, FailingEmbedder())

    assert store.stored_chunks(LAW) == chunks
    assert store.stored_embeddings(LAW) == vectors
    assert store.stored_fixed_state(LAW) == state


def test_embedding_failure_on_a_first_run_writes_nothing(tmp_path: Path) -> None:
    store = FakeFixedChunkStore()

    with pytest.raises(EmbeddingError, match="not available"):
        ingest_fixed_law(write_law(tmp_path, long_text()), tmp_path, store, FailingEmbedder())

    assert store.stored_fixed_state(LAW) is None
    assert store.stored_chunks(LAW) == []


def real_vectors(source: LawSource, raw_dir: Path) -> list[tuple[float, ...]]:
    return FakeEmbedder().embed([chunk.metin for chunk in default_chunks(source, raw_dir)])


@pytest.mark.parametrize("change", ["fewer", "more"])
def test_rejects_a_wrong_number_of_vectors(tmp_path: Path, change: str) -> None:
    source = write_law(tmp_path, long_text())
    vectors = real_vectors(source, tmp_path)
    wrong = vectors[:-1] if change == "fewer" else [*vectors, vectors[0]]
    store = FakeFixedChunkStore()

    with pytest.raises(EmbeddingError, match="vectors"):
        ingest_fixed_law(source, tmp_path, store, FixedVectorsEmbedder(wrong))

    assert store.stored_fixed_state(LAW) is None
    assert store.stored_chunks(LAW) == []


def test_rejects_a_vector_that_is_not_finite(tmp_path: Path) -> None:
    source = write_law(tmp_path, long_text())
    vectors = real_vectors(source, tmp_path)
    broken = [(math.nan,) + (0.0,) * (EMBEDDING_DIMENSION - 1), *vectors[1:]]
    store = FakeFixedChunkStore()

    with pytest.raises(EmbeddingError, match="non-finite"):
        ingest_fixed_law(source, tmp_path, store, FixedVectorsEmbedder(broken))

    assert store.stored_fixed_state(LAW) is None
    assert store.stored_chunks(LAW) == []
