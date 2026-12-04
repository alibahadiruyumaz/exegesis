"""Ingest one law: read, verify, parse, chunk, and store it (spec.md FR-1)."""

import logging
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from exegesis.ingestion.chunker import CHUNK_CHAR_LIMIT, chunk_law, chunk_set_hash
from exegesis.ingestion.models import LawSource
from exegesis.ingestion.parser import parse_articles
from exegesis.ingestion.ports import ChunkStore, StoredHashes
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
