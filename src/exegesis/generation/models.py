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
