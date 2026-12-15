"""Split articles into retrieval chunks (spec.md FR-2, ADR-0001, ADR-0006)."""

import json
from itertools import groupby

from exegesis.ingestion.models import Article, Chunk
from exegesis.ingestion.normalize import text_hash
from exegesis.ingestion.paragraphs import paragraph_numbers
from exegesis.ingestion.parser import ParseError

# Provisional; its effect on retrieval is not measured yet, planned for Day 10 (ADR-0006).
CHUNK_CHAR_LIMIT = 1500


def chunk_article(article: Article, limit: int = CHUNK_CHAR_LIMIT) -> list[Chunk]:
    """Return the article as one chunk, or one chunk per paragraph if it is long.

    An article is long when its blocks joined with "\\n" exceed ``limit``
    characters. The blocks of a paragraph, including items and a closing line
    after items, stay together. Joining the chunk texts with "\\n" gives back
    the article text exactly.

    Raises ParseError, naming the article, if a paragraph prefix occurs twice.
    """
    text = "\n".join(article.paragraphs)
    if len(text) <= limit:
        return [_chunk(article, None, text)]
    try:
        numbers = paragraph_numbers(article.paragraphs)
    except ParseError as error:
        raise ParseError(f"law {article.kanun_no} article {article.madde_no}: {error}") from error
    return [
        _chunk(article, number, "\n".join(block for _, block in run))
        for number, run in groupby(zip(numbers, article.paragraphs, strict=True), key=_first)
    ]


def chunk_law(articles: list[Article], limit: int = CHUNK_CHAR_LIMIT) -> list[Chunk]:
    """Return the chunks of all articles of a law, in document order."""
    return [chunk for article in articles for chunk in chunk_article(article, limit)]


def embedding_text(chunk: Chunk) -> str:
    """Return the text that is embedded: the heading, a newline and the chunk text.

    Without a heading it is the chunk text alone. Stored text, citation and
    full-text search never see the heading (ADR-0006, Day 10 addendum).
    """
    return chunk.metin if chunk.baslik is None else f"{chunk.baslik}\n{chunk.metin}"


def chunk_set_hash(chunks: list[Chunk]) -> str:
    """Return a SHA-256 that changes when any chunk key, section, heading or text changes.

    Each chunk contributes one JSON line of (madde_no, fikra_no, bolum, baslik,
    metin_hash), in order. Ingest compares it to skip unchanged laws (ADR-0006).
    """
    lines = (
        json.dumps(
            [chunk.madde_no, chunk.fikra_no, chunk.bolum, chunk.baslik, chunk.metin_hash],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        for chunk in chunks
    )
    return text_hash("\n".join(lines))


def _first(pair: tuple[int, str]) -> int:
    return pair[0]


def _chunk(article: Article, fikra_no: int | None, text: str) -> Chunk:
    return Chunk(
        kanun_no=article.kanun_no,
        madde_no=article.madde_no,
        fikra_no=fikra_no,
        bolum=article.bolum,
        metin=text,
        metin_hash=text_hash(text),
        baslik=article.baslik,
    )
