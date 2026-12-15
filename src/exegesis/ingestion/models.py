"""Domain objects of the ingestion layer."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, slots=True)
class Article:
    """One article of a law.

    ``madde_no`` carries the article kind: "5", "5/A", "Ek 1" or "Geçici 1".

    ``paragraphs`` holds the text blocks of the article in order. It is not one
    entry per paragraph (fıkra): the paragraph number comes from a leading "(n) "
    prefix. An entry without that prefix, such as an item (bent) or a closing line
    after items, belongs to the numbered paragraph before it. Articles without any
    "(n) " prefix (for example 4857 article 92) use the 1-based position instead.
    If the first entry has no prefix but a later one does, the first entry is
    paragraph 1.

    ``bolum`` is the last part/chapter heading seen before the article. For "Ek"
    and "Geçici" articles this inherited value is positional only.

    ``resmi_gazete_tarihi`` is the date the law was first published in the Official
    Gazette. It does not change with later amendments and is not the date the
    source file was downloaded.

    ``metin_hash`` is the SHA-256 of the UTF-8 bytes of the normalized paragraphs
    joined with "\\n". The article label, heading and section are not included. A
    heading change is caught by the hash of the whole law text, so that law has to
    be ingested again from the start; skipping articles by ``metin_hash`` alone
    would miss it.

    ``baslik`` is the heading line printed above the article label, or None when
    there is none. It is not part of ``paragraphs`` and not of ``metin_hash``; it
    only enters the text that is embedded (ADR-0006, Day 10 addendum).
    """

    kanun_no: int
    kanun_adi: str
    madde_no: str
    bolum: str | None
    paragraphs: tuple[str, ...]
    resmi_gazete_tarihi: date
    metin_hash: str
    baslik: str | None = None


@dataclass(frozen=True, slots=True)
class Chunk:
    """One retrieval unit: a whole article, or one paragraph of a long article.

    ``fikra_no`` is None when the chunk is the whole article. ``metin`` is the raw
    text of the article or paragraph blocks joined with "\\n"; no article number
    or heading is added to it. ``metin_hash`` is the SHA-256 of ``metin``; for a
    whole-article chunk it equals ``Article.metin_hash``. ``baslik`` is the heading
    of the article (every chunk of a split article has the same one); it is not
    part of ``metin`` or ``metin_hash``.
    """

    kanun_no: int
    madde_no: str
    fikra_no: int | None
    bolum: str | None
    metin: str
    metin_hash: str
    baslik: str | None = None


@dataclass(frozen=True, slots=True)
class LawSource:
    """One entry of the source manifest (``data/sources.json``).

    ``kaynak_tarihi`` is the manifest's ``indirme_tarihi``: the date the
    consolidated text was downloaded, so the date whose state of the law the text
    shows (``spec.md`` FR-2). ``resmi_gazete_tarihi`` is the first publication date.

    ``text_sha256`` is the SHA-256 of the normalized text of the law, as computed
    by ``normalize_text`` and ``text_hash``.
    """

    kanun_no: int
    kanun_adi: str
    resmi_gazete_tarihi: date
    kaynak_tarihi: date
    text_sha256: str
