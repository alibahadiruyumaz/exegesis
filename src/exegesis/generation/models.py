"""Domain objects of the generation layer."""

from dataclasses import dataclass
from enum import StrEnum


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


class Outcome(StrEnum):
    """How a question ended.

    ``UNVERIFIED`` means the model replied twice without passing the checks.
    """

    ANSWERED = "answered"
    REFUSED = "refused"
    UNVERIFIED = "unverified"


class RefusalReason(StrEnum):
    """Why a question was refused (FR-6)."""

    LOW_RETRIEVAL = "low_retrieval"
    NO_SOURCE = "no_source"


@dataclass(frozen=True, slots=True)
class Citation:
    """A verified citation. ``snippet`` is cut from the retrieved passage."""

    kanun_no: int
    madde_no: str
    snippet: str


@dataclass(frozen=True, slots=True)
class Answer:
    """The result of one question.

    ``text`` and ``citations`` are empty unless ``outcome`` is ``ANSWERED``.
    ``refusal_reason`` is set only when it is ``REFUSED``.
    """

    outcome: Outcome
    text: str
    citations: tuple[Citation, ...]
    refusal_reason: RefusalReason | None
    disclaimer: str

    def __post_init__(self) -> None:
        if self.text and self.outcome is not Outcome.ANSWERED:
            raise ValueError("text needs an answered outcome")
        if self.citations and self.outcome is not Outcome.ANSWERED:
            raise ValueError("citations need an answered outcome")
        if self.refusal_reason is not None and self.outcome is not Outcome.REFUSED:
            raise ValueError("refusal_reason needs a refused outcome")
