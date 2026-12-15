"""Split the plain text of a law into articles."""

import logging
import re
from dataclasses import dataclass, field
from datetime import date

from exegesis.ingestion.models import Article
from exegesis.ingestion.normalize import normalize_text, text_hash

logger = logging.getLogger(__name__)

# "Madde 1 - ...", "MADDE 5/A- ...", "Ek Madde 1 – ...", "GEÇİCİ MADDE 1- ...".
# The dash may be missing only before a repeal marker: "Madde 4 (Mülga: ...)".
_LABEL = re.compile(
    r"^(?P<kind>Ek |EK |Geçici |GEÇİCİ )?(?:Madde|MADDE) (?P<number>\d+(?:/[A-ZÇĞİÖŞÜ])?)"
    r" ?(?:[-–—] ?|(?=\(Mülga))(?P<body>.*)$"
)
_SECTION = re.compile(r"^[A-ZÇĞİÖŞÜ ]+ (?P<level>KISIM|BÖLÜM)$")
# Start of the amendment table or of a schedule; no article text follows.
_TRAILER = re.compile(r"^(?:\d{4} SAYILI |\([IVX]+\) SAYILI (?:CETVEL|LİSTE))")
# Items (bent): "a) ", "aa) ", "1) ", "1. ".
_ITEM = re.compile(r"^(?:[a-zçğıöşü]{1,2}\)|\d{1,2}[.)]) ")
# Body lines end in punctuation, possibly followed by a footnote number.
_SENTENCE_END = re.compile(r"[.;:,)]\d{0,3}$")
_MAX_HEADING_LENGTH = 120


class ParseError(ValueError):
    """The text cannot be split into a consistent list of articles."""


@dataclass
class _Draft:
    key: str
    bolum: str | None
    first_line: str
    lines: list[str] = field(default_factory=list)

    def drop_heading(self) -> None:
        """Remove the next article's heading if it was collected here."""
        if not self.lines:
            return
        last = self.lines[-1]
        if len(last) <= _MAX_HEADING_LENGTH and not _SENTENCE_END.search(last):
            self.lines.pop()


@dataclass
class _Sections:
    part: str | None = None
    chapter: str | None = None

    def enter(self, level: str, name: str) -> None:
        if level == "KISIM":
            self.part, self.chapter = name, None
        else:
            self.chapter = name

    def current(self) -> str | None:
        return " / ".join(name for name in (self.part, self.chapter) if name) or None


def parse_articles(
    text: str, *, kanun_no: int, kanun_adi: str, resmi_gazete_tarihi: date
) -> list[Article]:
    """Return the articles of a law in document order.

    Raises ParseError if there is no article or an article key occurs twice.
    """
    drafts = _collect_drafts(_body_lines(text))
    if not drafts:
        raise ParseError("no article found")

    articles: list[Article] = []
    seen: set[str] = set()
    for draft in drafts:
        if draft.key in seen:
            raise ParseError(f"duplicate article key: {draft.key}")
        seen.add(draft.key)
        paragraphs = _group_paragraphs(draft)
        articles.append(
            Article(
                kanun_no=kanun_no,
                kanun_adi=kanun_adi,
                madde_no=draft.key,
                bolum=draft.bolum,
                paragraphs=paragraphs,
                resmi_gazete_tarihi=resmi_gazete_tarihi,
                metin_hash=text_hash("\n".join(paragraphs)),
            )
        )
    logger.info("parsed %d articles of law %d", len(articles), kanun_no)
    return articles


def _body_lines(text: str) -> list[str]:
    """Return the non-blank normalized lines before the trailer."""
    lines: list[str] = []
    for line in normalize_text(text).split("\n"):
        if _TRAILER.match(line):
            break
        if line:
            lines.append(line)
    return lines


def _collect_drafts(lines: list[str]) -> list[_Draft]:
    drafts: list[_Draft] = []
    sections = _Sections()
    open_draft: _Draft | None = None
    pending_section: tuple[str, str] | None = None

    for line in lines:
        if pending_section:
            level, name = pending_section
            sections.enter(level, f"{name} {line}")
            pending_section = None
        elif section := _SECTION.match(line):
            pending_section = (section["level"], line)
            open_draft = None
        elif label := _LABEL.match(line):
            if open_draft:
                open_draft.drop_heading()
            open_draft = _Draft(_article_key(label), sections.current(), label["body"])
            drafts.append(open_draft)
        elif open_draft:
            open_draft.lines.append(line)
    return drafts


def _article_key(label: re.Match[str]) -> str:
    # Compare prefixes instead of changing case: str.lower() mangles Turkish "İ".
    kind = label["kind"]
    if kind is None:
        return label["number"]
    return f"{'Ek' if kind.startswith('E') else 'Geçici'} {label['number']}"


def _group_paragraphs(draft: _Draft) -> tuple[str, ...]:
    paragraphs: list[str] = []
    for line in (draft.first_line, *draft.lines):
        if not line:
            continue
        if paragraphs and _ITEM.match(line):
            paragraphs[-1] = f"{paragraphs[-1]}\n{line}"
        else:
            paragraphs.append(line)
    return tuple(paragraphs)
