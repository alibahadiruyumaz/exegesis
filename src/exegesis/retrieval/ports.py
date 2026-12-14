"""The interface a retriever offers to the layers above it.

``evaluation`` measures retrievers and ``generation`` will answer from them, so
the interface lives in ``retrieval``, below both.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from exegesis.ingestion.ports import EmbeddingIdentity


class RetrievalError(RuntimeError):
    """The index cannot be searched. The message never carries connection details."""


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    """One retrieved chunk of text.

    ``sira`` is its position within the law ``kanun_no``. ``score`` ranks the
    chunk within the search that returned it, higher is better. Its scale depends
    on that search: cosine similarity to the question (vector), ``ts_rank_cd``
    (full-text) or the reciprocal rank fusion sum (hybrid), so scores of different
    searches are not comparable.
    ``articles`` lists ``(kanun_no, madde_no)`` pairs. It has more than one entry
    when a chunk spans articles, as fixed-size chunking can, and is empty when
    the chunk touches no article.
    """

    kanun_no: int
    sira: int
    articles: tuple[tuple[int, str], ...]
    score: float


class ChunkSearch(Protocol):
    """What the vector retriever needs from a store of chunks."""

    def stored_identities(self) -> frozenset[EmbeddingIdentity | None]:
        """Return the identities of all laws that have chunks.

        None stands for a law stored without one, or one the index holds only
        partly embedded. Empty means nothing is indexed.
        """
        ...

    def nearest(self, embedding: tuple[float, ...], k: int) -> Sequence[RetrievedChunk]:
        """Return at most ``k`` embedded chunks, most similar first.

        Ties are ordered by ``kanun_no``, then ``sira``.
        """
        ...


class TextSearch(Protocol):
    """What the hybrid retriever needs from a full-text search of the chunks."""

    def matching(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        """Return at most ``k`` chunks sharing a term with ``question``, best first.

        One shared term is enough. ``question`` is plain text, never a query
        language. What a term is (suffixes, stopwords) and how matches are
        scored is up to the adapter; scores are above 0, higher is better.
        Ties are ordered by ``kanun_no``, then ``sira``, which counts every
        chunk of the law in document order, as ``ChunkSearch`` does.
        """
        ...


class Retriever(Protocol):
    """Finds the chunks that are relevant to a question."""

    def retrieve(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        """Return at most ``k`` chunks, the most relevant first."""
        ...
