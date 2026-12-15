"""Article embedding service behaviour that needs no database.

The fake store implements the real ``ArticleEmbeddingStore`` port; tests check what
it holds afterwards (ADR-0006).
"""

from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from embedder_doubles import FailingEmbedder, FixedVectorsEmbedder, IdentifiedEmbedder
from fake_article_embedding_store import FakeArticleEmbeddingStore
from fake_embedder import FakeEmbedder

from exegesis.ingestion.chunker import CHUNK_CHAR_LIMIT, chunk_law, chunk_set_hash
from exegesis.ingestion.models import Chunk, LawSource
from exegesis.ingestion.normalize import normalize_text, text_hash
from exegesis.ingestion.parser import parse_articles
from exegesis.ingestion.ports import EmbeddingError, StorageError, StoredEmbeddingState
from exegesis.ingestion.service import IngestStatus, ingest_article_embeddings
from exegesis.ingestion.source import SourceError, read_verified_text

LAW = 4857
# Article 1 has two paragraphs, so a small chunk limit splits it.
TEXT = (
    "ÖRNEK KANUN\n"
    "Madde 1 - (1) Birinci fıkra metni burada yer alır.\n"
    "(2) İkinci fıkra metni burada yer alır.\n"
    "Madde 2 - Kısa madde.\n"
)


# The same law with section and article headings, so that its chunks have a heading.
TITLED_TEXT = (
    "BİRİNCİ BÖLÜM\n"
    "Genel Hükümler\n"
    "Amaç\n"
    "Madde 1 - (1) Birinci fıkra metni burada yer alır.\n"
    "(2) İkinci fıkra metni burada yer alır.\n"
    "Kapsam\n"
    "Madde 2 - Kısa madde.\n"
)


def write_law(raw_dir: Path, text: str = TEXT) -> LawSource:
    (raw_dir / f"{LAW}.txt").write_text(text, encoding="utf-8")
    return LawSource(
        kanun_no=LAW,
        kanun_adi="Örnek Kütüphane Kanunu",
        resmi_gazete_tarihi=date(2000, 1, 1),
        kaynak_tarihi=date(2026, 12, 2),
        text_sha256=text_hash(normalize_text(text)),
    )


def article_chunks(source: LawSource, raw_dir: Path, limit: int = CHUNK_CHAR_LIMIT) -> list[Chunk]:
    articles = parse_articles(
        read_verified_text(source, raw_dir),
        kanun_no=source.kanun_no,
        kanun_adi=source.kanun_adi,
        resmi_gazete_tarihi=source.resmi_gazete_tarihi,
    )
    return chunk_law(articles, limit)


def ingested(
    raw_dir: Path, limit: int = CHUNK_CHAR_LIMIT
) -> tuple[LawSource, FakeArticleEmbeddingStore]:
    """A law whose article chunks are stored and not yet embedded."""
    source = write_law(raw_dir)
    store = FakeArticleEmbeddingStore()
    store.set_chunks(LAW, article_chunks(source, raw_dir, limit))
    return source, store


def test_embeds_the_text_of_every_article_chunk(tmp_path: Path) -> None:
    source, store = ingested(tmp_path, limit=60)
    embedder = FakeEmbedder()

    result = ingest_article_embeddings(source, tmp_path, store, embedder, chunk_char_limit=60)

    chunks = article_chunks(source, tmp_path, limit=60)
    assert [(c.madde_no, c.fikra_no) for c in chunks] == [("1", 1), ("1", 2), ("2", None)]
    assert result.status is IngestStatus.WRITTEN
    assert result.chunks == len(chunks)
    # These chunks have no heading: the input is the chunk text alone, without law name
    # or article number.
    assert store.stored_embeddings(LAW) == {
        (c.madde_no, c.fikra_no): embedder.embed([c.metin])[0] for c in chunks
    }
    assert store.stored_embedding_state(LAW) == StoredEmbeddingState(
        chunk_set_hash(chunks), embedder.identity.model, embedder.identity.revision
    )


def test_embeds_the_heading_and_the_text_when_chunks_have_a_heading(tmp_path: Path) -> None:
    source = write_law(tmp_path, TITLED_TEXT)
    store = FakeArticleEmbeddingStore()
    chunks = article_chunks(source, tmp_path, limit=60)
    store.set_chunks(LAW, chunks)
    embedder = FakeEmbedder()

    ingest_article_embeddings(source, tmp_path, store, embedder, chunk_char_limit=60)

    assert [c.baslik for c in chunks] == ["Amaç", "Amaç", "Kapsam"]
    assert store.stored_embeddings(LAW) == {
        (c.madde_no, c.fikra_no): embedder.embed([f"{c.baslik}\n{c.metin}"])[0] for c in chunks
    }


def test_embeds_again_when_only_a_heading_changed(tmp_path: Path) -> None:
    source = write_law(tmp_path, TITLED_TEXT)
    store = FakeArticleEmbeddingStore()
    store.set_chunks(LAW, article_chunks(source, tmp_path))
    ingest_article_embeddings(source, tmp_path, store, FakeEmbedder())
    before = store.stored_embeddings(LAW)

    # Same chunk texts and keys; the stored chunks (and so their embeddings) stay.
    renamed = write_law(tmp_path, TITLED_TEXT.replace("Amaç", "Hedef"))
    result = ingest_article_embeddings(renamed, tmp_path, store, FakeEmbedder())

    assert result.status is IngestStatus.WRITTEN
    after = store.stored_embeddings(LAW)
    assert after[("1", None)] != before[("1", None)]
    assert after[("2", None)] == before[("2", None)]


def test_skips_without_calling_the_embedder_when_nothing_changed(tmp_path: Path) -> None:
    source, store = ingested(tmp_path)
    ingest_article_embeddings(source, tmp_path, store, FakeEmbedder())

    result = ingest_article_embeddings(source, tmp_path, store, FailingEmbedder())

    assert result.status is IngestStatus.SKIPPED


def test_embeds_again_when_the_chunks_lost_their_embeddings(tmp_path: Path) -> None:
    source, store = ingested(tmp_path)
    ingest_article_embeddings(source, tmp_path, store, FakeEmbedder())
    store.set_chunks(LAW, article_chunks(source, tmp_path))  # rewritten: same set, no vectors

    result = ingest_article_embeddings(source, tmp_path, store, FakeEmbedder())

    assert result.status is IngestStatus.WRITTEN
    assert None not in store.stored_embeddings(LAW).values()


@pytest.mark.parametrize("field", ["chunk_set_hash", "embedding_model", "embedding_revision"])
def test_embeds_again_when_one_recorded_field_differs(tmp_path: Path, field: str) -> None:
    source, store = ingested(tmp_path)
    ingest_article_embeddings(source, tmp_path, store, FakeEmbedder())
    current = store.stored_embedding_state(LAW)
    assert current is not None
    store.set_state(LAW, replace(current, **{field: "other"}))

    result = ingest_article_embeddings(source, tmp_path, store, FakeEmbedder())

    assert result.status is IngestStatus.WRITTEN
    assert store.stored_embedding_state(LAW) == current


def test_embeds_again_with_the_new_model(tmp_path: Path) -> None:
    source, store = ingested(tmp_path)
    ingest_article_embeddings(source, tmp_path, store, FakeEmbedder())

    ingest_article_embeddings(source, tmp_path, store, IdentifiedEmbedder(model="model-b"))

    state = store.stored_embedding_state(LAW)
    assert state is not None and state.embedding_model == "model-b"


def test_embedding_failure_writes_nothing(tmp_path: Path) -> None:
    source, store = ingested(tmp_path)

    with pytest.raises(EmbeddingError, match="not available"):
        ingest_article_embeddings(source, tmp_path, store, FailingEmbedder())

    assert set(store.stored_embeddings(LAW).values()) == {None}
    assert store.stored_embedding_state(LAW) is None


def test_rejects_a_wrong_number_of_vectors(tmp_path: Path) -> None:
    source, store = ingested(tmp_path)
    one_vector = FakeEmbedder().embed(["tek"])

    with pytest.raises(EmbeddingError, match="vectors"):
        ingest_article_embeddings(source, tmp_path, store, FixedVectorsEmbedder(one_vector))

    assert store.stored_embedding_state(LAW) is None


def test_fails_when_the_stored_chunks_were_made_with_another_limit(tmp_path: Path) -> None:
    source, store = ingested(tmp_path, limit=60)

    with pytest.raises(StorageError):
        ingest_article_embeddings(source, tmp_path, store, FakeEmbedder())

    assert set(store.stored_embeddings(LAW).values()) == {None}


def test_rejects_text_that_does_not_match_the_manifest_hash(tmp_path: Path) -> None:
    source, store = ingested(tmp_path)

    with pytest.raises(SourceError, match="does not match manifest"):
        ingest_article_embeddings(
            replace(source, text_sha256="0" * 64), tmp_path, store, FakeEmbedder()
        )

    assert store.stored_embedding_state(LAW) is None
