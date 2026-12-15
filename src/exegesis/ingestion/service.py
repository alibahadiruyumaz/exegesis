"""Ingest one law: read, verify, parse, chunk, and store it (spec.md FR-1)."""

import logging
from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from exegesis.ingestion.chunker import CHUNK_CHAR_LIMIT, chunk_law, chunk_set_hash, embedding_text
from exegesis.ingestion.fixed_chunker import (
    FIXED_CHUNK_OVERLAP,
    FIXED_CHUNK_SIZE,
    FixedChunk,
    chunk_fixed,
    fixed_chunk_set_hash,
)
from exegesis.ingestion.models import LawSource
from exegesis.ingestion.parser import parse_articles
from exegesis.ingestion.ports import (
    ArticleEmbeddingStore,
    ChunkStore,
    EmbeddedArticleChunk,
    EmbeddedChunk,
    Embedder,
    EmbeddingError,
    FixedChunkStore,
    StoredEmbeddingState,
    StoredFixedState,
    StoredHashes,
)
from exegesis.ingestion.source import read_verified_text

logger = logging.getLogger(__name__)


class IngestStatus(StrEnum):
    WRITTEN = "written"
    METADATA_UPDATED = "metadata_updated"
    SKIPPED = "skipped"


@dataclass(frozen=True, slots=True)
class IngestResult:
    kanun_no: int
    articles: int
    chunks: int
    status: IngestStatus


def ingest_law(
    source: LawSource,
    raw_dir: Path,
    store: ChunkStore,
    chunk_char_limit: int = CHUNK_CHAR_LIMIT,
) -> IngestResult:
    """Store the law's chunks unless the stored text and chunk set are unchanged.

    Chunks are rewritten when either the text hash or the chunk set hash
    differs from what is stored, so a parser or chunking change is picked up even
    when the text is the same. When both match, only the law's name, dates and
    chunk limit are brought up to date.
    """
    text = read_verified_text(source, raw_dir)
    articles = parse_articles(
        text,
        kanun_no=source.kanun_no,
        kanun_adi=source.kanun_adi,
        resmi_gazete_tarihi=source.resmi_gazete_tarihi,
    )
    chunks = chunk_law(articles, chunk_char_limit)
    current = StoredHashes(source.text_sha256, chunk_set_hash(chunks))

    if store.stored_hashes(source.kanun_no) != current:
        store.replace_law(source, chunks, current.chunk_set_hash, chunk_char_limit)
        status = IngestStatus.WRITTEN
    elif store.update_law_metadata(source, chunk_char_limit):
        status = IngestStatus.METADATA_UPDATED
    else:
        status = IngestStatus.SKIPPED

    logger.info(
        "law=%d articles=%d chunks=%d status=%s",
        source.kanun_no,
        len(articles),
        len(chunks),
        status,
    )
    return IngestResult(source.kanun_no, len(articles), len(chunks), status)


@dataclass(frozen=True, slots=True)
class FixedIngestResult:
    kanun_no: int
    chunks: int
    status: IngestStatus


def ingest_fixed_law(
    source: LawSource, raw_dir: Path, fixed_store: FixedChunkStore, embedder: Embedder
) -> FixedIngestResult:
    """Store and embed the law's fixed-size chunks unless the stored ones are unchanged.

    The law row must already exist (``ingest_law`` writes it). The text is read and
    parsed here again, on purpose: the two paths stay independent. Chunks are
    rewritten when the stored state (chunk set, size, overlap, embedding model and
    revision) differs from the current one. Only then is the embedder called, once,
    and before the store is written: an ``EmbeddingError`` leaves the store as it was.
    """
    text = read_verified_text(source, raw_dir)
    articles = parse_articles(
        text,
        kanun_no=source.kanun_no,
        kanun_adi=source.kanun_adi,
        resmi_gazete_tarihi=source.resmi_gazete_tarihi,
    )
    chunks = chunk_fixed(articles)
    identity = embedder.identity
    state = StoredFixedState(
        chunk_set_hash=fixed_chunk_set_hash(chunks),
        size=FIXED_CHUNK_SIZE,
        overlap=FIXED_CHUNK_OVERLAP,
        embedding_model=identity.model,
        embedding_revision=identity.revision,
    )

    if fixed_store.stored_fixed_state(source.kanun_no) == state:
        status = IngestStatus.SKIPPED
    else:
        fixed_store.replace_fixed_chunks(source.kanun_no, _embed_chunks(chunks, embedder), state)
        status = IngestStatus.WRITTEN

    logger.info("law=%d fixed_chunks=%d status=%s", source.kanun_no, len(chunks), status)
    return FixedIngestResult(source.kanun_no, len(chunks), status)


def _embed_chunks(chunks: Sequence[FixedChunk], embedder: Embedder) -> list[EmbeddedChunk]:
    vectors = _embed_texts([chunk.metin for chunk in chunks], embedder)
    return [EmbeddedChunk(chunk, vector) for chunk, vector in zip(chunks, vectors, strict=True)]


@dataclass(frozen=True, slots=True)
class ArticleEmbeddingResult:
    kanun_no: int
    chunks: int
    status: IngestStatus


def ingest_article_embeddings(
    source: LawSource,
    raw_dir: Path,
    store: ArticleEmbeddingStore,
    embedder: Embedder,
    chunk_char_limit: int = CHUNK_CHAR_LIMIT,
) -> ArticleEmbeddingResult:
    """Embed the law's article chunks unless the stored embeddings are up to date.

    The chunks must already be stored (``ingest_law`` writes them), with the same
    ``chunk_char_limit``; the text is read and chunked here again to get them. The
    input of the embedder is the article heading (if any), a newline and the chunk
    text (``embedding_text``, ADR-0006 Day 10 addendum). They are embedded again when
    the chunk set (which includes the heading), model or revision differs from the
    record, or a chunk has no embedding. Only then is the embedder called, once, and
    before the store is written: an ``EmbeddingError`` leaves the store as it was.
    """
    text = read_verified_text(source, raw_dir)
    articles = parse_articles(
        text,
        kanun_no=source.kanun_no,
        kanun_adi=source.kanun_adi,
        resmi_gazete_tarihi=source.resmi_gazete_tarihi,
    )
    chunks = chunk_law(articles, chunk_char_limit)
    identity = embedder.identity
    state = StoredEmbeddingState(chunk_set_hash(chunks), identity.model, identity.revision)

    if store.stored_embedding_state(source.kanun_no) == state:
        status = IngestStatus.SKIPPED
    else:
        vectors = _embed_texts([embedding_text(chunk) for chunk in chunks], embedder)
        embedded = [
            EmbeddedArticleChunk(chunk, vector)
            for chunk, vector in zip(chunks, vectors, strict=True)
        ]
        store.write_embeddings(source.kanun_no, embedded, state)
        status = IngestStatus.WRITTEN

    logger.info("law=%d embedded_chunks=%d status=%s", source.kanun_no, len(chunks), status)
    return ArticleEmbeddingResult(source.kanun_no, len(chunks), status)


def _embed_texts(texts: list[str], embedder: Embedder) -> list[tuple[float, ...]]:
    vectors = embedder.embed(texts)
    if len(vectors) != len(texts):
        raise EmbeddingError(
            f"the embedder returned {len(vectors)} vectors for {len(texts)} chunks"
        )
    return vectors
