"""Fixed-size chunking of a whole law: baseline A of the eval (spec.md section 8)."""

import json
from collections.abc import Sequence
from dataclasses import dataclass

from exegesis.ingestion.models import Article
from exegesis.ingestion.normalize import text_hash

# Provisional; not tuned before Day 10 (ROADMAP.md). Definition: ADR-0001, "Baseline A".
FIXED_CHUNK_SIZE = 1000
FIXED_CHUNK_OVERLAP = 200


@dataclass(frozen=True, slots=True)
class FixedChunk:
    """One window of the law text; it can cover several articles.

    ``start`` and ``end`` are character offsets, half-open ``[start, end)``, in the
    law text (the article texts joined with "\\n"). ``metin`` is ``text[start:end]``.
    ``articles`` lists ``(kanun_no, madde_no)`` of every article whose text overlaps
    the window, in document order; the type matches ``RetrievedChunk.articles``.
    ``sira`` is the 0-based position of the chunk in the law.
    """

    kanun_no: int
    sira: int
    start: int
    end: int
    metin: str
    metin_hash: str
    articles: tuple[tuple[int, str], ...]


def chunk_fixed(
    articles: Sequence[Article],
    size: int = FIXED_CHUNK_SIZE,
    overlap: int = FIXED_CHUNK_OVERLAP,
) -> list[FixedChunk]:
    """Cut the text of one law into windows of at most ``size`` characters.

    The text is each article's paragraphs joined with "\\n", the articles joined with
    "\\n" in the given order; no heading or article number is added. A window ends at
    the last whitespace that leaves it longer than ``overlap``; if there is none (a
    word longer than the window) it is cut at ``size``. The next window starts on the
    first word that begins at or after ``end - overlap``, so the overlap is at most
    ``overlap`` characters and both ends of a window lie on word boundaries.

    Raises ValueError if ``overlap`` is not in ``[0, size)``, ``size`` is not
    positive, or the articles belong to more than one law.
    """
    if size <= 0 or not 0 <= overlap < size:
        raise ValueError(f"need size > 0 and 0 <= overlap < size, got {size=}, {overlap=}")
    if len({article.kanun_no for article in articles}) > 1:
        raise ValueError("articles must belong to one law")
    text, spans = _join(articles)
    if not text.strip():
        return []
    kanun_no = articles[0].kanun_no
    return [
        FixedChunk(
            kanun_no=kanun_no,
            sira=sira,
            start=start,
            end=end,
            metin=text[start:end],
            metin_hash=text_hash(text[start:end]),
            articles=tuple((kanun_no, madde_no) for madde_no in _articles_in(spans, start, end)),
        )
        for sira, (start, end) in enumerate(_windows(text, size, overlap))
    ]


def fixed_chunk_set_hash(chunks: Sequence[FixedChunk]) -> str:
    """Return a SHA-256 that changes when any window, its articles or its text changes.

    Each chunk contributes one JSON line of (sira, start, end, article numbers,
    metin_hash), in order. Ingest compares it to skip an unchanged law.
    """
    lines = (
        json.dumps(
            [c.sira, c.start, c.end, [madde_no for _, madde_no in c.articles], c.metin_hash],
            ensure_ascii=False,
            separators=(",", ":"),
        )
        for c in chunks
    )
    return text_hash("\n".join(lines))


def _join(articles: Sequence[Article]) -> tuple[str, list[tuple[int, int, str]]]:
    """Return the law text and the ``[start, end)`` span of each non-empty article."""
    parts: list[str] = []
    spans: list[tuple[int, int, str]] = []
    position = 0
    for article in articles:
        body = "\n".join(article.paragraphs)
        if body:
            spans.append((position, position + len(body), article.madde_no))
        parts.append(body)
        position += len(body) + 1
    return "\n".join(parts), spans


def _articles_in(spans: list[tuple[int, int, str]], start: int, end: int) -> list[str]:
    return [madde_no for a_start, a_end, madde_no in spans if a_start < end and a_end > start]


def _windows(text: str, size: int, overlap: int) -> list[tuple[int, int]]:
    windows: list[tuple[int, int]] = []
    start = 0
    while start + size < len(text):
        end, hard = _cut_end(text, start, size, overlap)
        windows.append((start, end))
        following = _next_start(text, end, overlap, hard)
        assert following > start, "each window must start after the previous one"
        start = following
        if start >= len(text):
            return windows
    windows.append((start, len(text)))
    return windows


def _cut_end(text: str, start: int, size: int, overlap: int) -> tuple[int, bool]:
    """Return the window end and whether it is a hard cut inside a word."""
    window_end = start + size
    for index in range(window_end - 1, start + overlap, -1):
        if text[index].isspace():
            return index, False
    return window_end, True


def _next_start(text: str, end: int, overlap: int, hard: bool) -> int:
    start = end - overlap
    if not text[start - 1].isspace():
        space = next((i for i in range(start, end) if text[i].isspace()), None)
        if space is not None:
            start = space + 1
        elif not hard:
            start = end
    while start < len(text) and text[start].isspace():
        start += 1
    return start
