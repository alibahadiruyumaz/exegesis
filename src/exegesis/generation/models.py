"""Domain objects of the generation layer."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Passage:
    """The text of one retrieved chunk, with the articles it covers.

    ``articles`` lists ``(kanun_no, madde_no)`` pairs, as ``RetrievedChunk`` does.
    It has more than one entry when a chunk spans articles, and is empty when the
    chunk touches no article.
    """

    kanun_no: int
    articles: tuple[tuple[int, str], ...]
    text: str


@dataclass(frozen=True, slots=True)
class CitedArticle:
    """An article the model cited, as the model wrote it.

    ``madde_no`` is compared as written: only the canonical labels of the parser
    ("5", "5/A", "Ek 1", "Geçici 1") can match a retrieved article.
    """

    kanun_no: int
    madde_no: str


@dataclass(frozen=True, slots=True)
class ValidationResult:
    """Which cited articles were among the retrieved passages.

    Each article appears once, in the order it was first cited. ``ok`` needs at
    least one match and no miss, so an answer without a citation is not ok.
    """

    matched: tuple[CitedArticle, ...]
    unmatched: tuple[CitedArticle, ...]

    @property
    def ok(self) -> bool:
        return bool(self.matched) and not self.unmatched
