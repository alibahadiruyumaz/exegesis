"""The interface a retriever offers to the layers above it.

``evaluation`` measures retrievers and ``generation`` will answer from them, so
the interface lives in ``retrieval``, below both.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    """One retrieved chunk of text, identified by the articles it holds.

    ``articles`` lists ``(kanun_no, madde_no)`` pairs. It has more than one entry
    when a chunk spans articles, as fixed-size chunking can.
    """

    articles: tuple[tuple[int, str], ...]


class Retriever(Protocol):
    """Finds the chunks that are relevant to a question."""

    def retrieve(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        """Return at most ``k`` chunks, the most relevant first."""
        ...
