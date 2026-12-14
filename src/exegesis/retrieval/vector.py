"""Vector search over the chunks of one index (baselines A and B, ADR-0002)."""

from collections.abc import Sequence

from exegesis.ingestion.ports import Embedder, EmbeddingError
from exegesis.retrieval.ports import ChunkSearch, RetrievalError, RetrievedChunk

# The retriever does not know which index it searches, so both ways are named.
_HOW_TO_INDEX = "ingest with --chunking fixed or --embed-articles"


class VectorRetriever:
    """Embeds the question and returns the nearest chunks; implements ``Retriever``."""

    def __init__(self, search: ChunkSearch, embedder: Embedder) -> None:
        self._search = search
        self._embedder = embedder

    def retrieve(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        """Return at most ``k`` chunks, the most similar first.

        Raises ValueError if ``k`` is below 1, RetrievalError if nothing is indexed
        or the index was built with another embedding identity (the question is
        then not embedded), and EmbeddingError if the embedder fails.
        """
        if k < 1:
            raise ValueError(f"k must be at least 1, got {k}")
        self._check_index()
        vectors = self._embedder.embed([question])
        if len(vectors) != 1:
            raise EmbeddingError(f"the embedder returned {len(vectors)} vectors for 1 question")
        return self._search.nearest(vectors[0], k)

    def _check_index(self) -> None:
        stored = self._search.stored_identities()
        if not stored:
            raise RetrievalError(f"nothing is indexed: {_HOW_TO_INDEX}")
        if stored != {self._embedder.identity}:
            raise RetrievalError(
                f"the index was built with another embedding model or revision: {_HOW_TO_INDEX}"
            )
