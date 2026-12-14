"""Interfaces the ingestion layer needs from the outside (ADR-0006).

The ingestion layer owns these interfaces; storage adapters in
``exegesis.infrastructure`` implement them. Ingestion never imports a driver.
"""

import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from exegesis.ingestion.fixed_chunker import FixedChunk
from exegesis.ingestion.models import Chunk, LawSource


@dataclass(frozen=True, slots=True)
class StoredHashes:
    """What the store recorded for a law at its last write."""

    text_sha256: str
    chunk_set_hash: str


EMBEDDING_DIMENSION = 1024
"""Length of every embedding; matches ``embedding vector(1024)`` in schema.sql (ADR-0002)."""


EMBEDDING_NORM_TOLERANCE = 1e-5
"""Largest allowed ``abs(norm - 1)`` of an embedding.

Leaves room for float32 output. The real deviation is measured in the adapter
step and the bound is tightened if needed (ADR-0002). Adapters and tests share
this one constant.
"""


class EmbeddingError(RuntimeError):
    """The embedder cannot be used or returned an unusable result.

    The message never carries file paths or the underlying library's error text.
    """


@dataclass(frozen=True, slots=True)
class EmbeddingIdentity:
    """Which model and revision produced the vectors (ADR-0002).

    It does not cover input transformation: if the text given to the model is
    changed (for example a title is added), that needs its own version.
    """

    model: str
    revision: str


@dataclass(frozen=True, slots=True)
class EmbeddedChunk:
    """A fixed-size chunk together with its embedding.

    Building one checks the vector, so no store ever receives a wrong length or a
    NaN/inf component; either raises ``EmbeddingError``.
    """

    chunk: FixedChunk
    embedding: tuple[float, ...]

    def __post_init__(self) -> None:
        _check_embedding(self.embedding)


@dataclass(frozen=True, slots=True)
class EmbeddedArticleChunk:
    """An article-based chunk together with its embedding.

    The vector is checked as for ``EmbeddedChunk``.
    """

    chunk: Chunk
    embedding: tuple[float, ...]

    def __post_init__(self) -> None:
        _check_embedding(self.embedding)


def _check_embedding(embedding: tuple[float, ...]) -> None:
    if len(embedding) != EMBEDDING_DIMENSION:
        raise EmbeddingError(
            f"embedding has length {len(embedding)}, expected {EMBEDDING_DIMENSION}"
        )
    if not all(math.isfinite(value) for value in embedding):
        raise EmbeddingError("embedding has a non-finite component")


class Embedder(Protocol):
    """Turns texts into vectors for similarity search (ADR-0002)."""

    @property
    def identity(self) -> EmbeddingIdentity:
        """The model and revision behind the vectors; read-only.

        Reading it never loads the model.
        """
        ...

    def embed(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        """Return one vector per text, in the order of ``texts``.

        - No texts give an empty list.
        - Every vector has ``EMBEDDING_DIMENSION`` finite components and unit
          L2 norm (within ``EMBEDDING_NORM_TOLERANCE``), so cosine similarity is
          the dot product and matches pgvector's ``<=>``.
        - An unusable embedder or result raises ``EmbeddingError``.
        - The same text always gives the same vector, and a text's vector does
          not depend on the other texts in the call.
        - Empty or whitespace-only text is allowed and still gives a unit vector.
        """
        ...


class StorageError(RuntimeError):
    """The store cannot be used. The message never carries connection details."""


class ChunkStore(Protocol):
    """Persistent storage for laws and their chunks."""

    def stored_hashes(self, kanun_no: int) -> StoredHashes | None:
        """Return the hashes stored for the law, or None if it was never written."""
        ...

    def replace_law(
        self,
        source: LawSource,
        chunks: Sequence[Chunk],
        chunk_set_hash: str,
        chunk_char_limit: int,
    ) -> None:
        """Write the law row and replace all of its chunks, in one transaction."""
        ...

    def update_law_metadata(self, source: LawSource, chunk_char_limit: int) -> bool:
        """Bring the law row's name, dates and chunk limit in line with the inputs.

        Called when the stored text and chunk set are unchanged. The chunk limit
        is recorded here too: a new limit can leave every chunk the same, and the
        row must still show the limit in use.

        Returns True if a value changed, False if the row already matched.
        """
        ...


@dataclass(frozen=True, slots=True)
class StoredFixedState:
    """How the stored fixed chunks of a law were made and embedded.

    ``embedding_model`` and ``embedding_revision`` are both set or both None; a store
    rejects a half-filled pair with ``StorageError``.
    """

    chunk_set_hash: str
    size: int
    overlap: int
    embedding_model: str | None
    embedding_revision: str | None


class FixedChunkStore(Protocol):
    """Persistent storage for the fixed-size chunks of a law (baseline A)."""

    def stored_fixed_state(self, kanun_no: int) -> StoredFixedState | None:
        """Return the state stored for the law, or None if it has none."""
        ...

    def replace_fixed_chunks(
        self, kanun_no: int, chunks: Sequence[EmbeddedChunk], state: StoredFixedState
    ) -> None:
        """Replace all fixed chunks and the state of the law, in one transaction.

        The law row must already exist, and ``state`` must carry the embedding
        identity. If the write fails, nothing changes and ``StorageError`` is
        raised.
        """
        ...


@dataclass(frozen=True, slots=True)
class StoredEmbeddingState:
    """Which chunk set of a law was embedded, and by which model."""

    chunk_set_hash: str
    embedding_model: str
    embedding_revision: str


class ArticleEmbeddingStore(Protocol):
    """Persistent storage for the embeddings of a law's article chunks (baseline B).

    The chunks themselves are written through ``ChunkStore``.
    """

    def stored_embedding_state(self, kanun_no: int) -> StoredEmbeddingState | None:
        """Return what the law was embedded with.

        None if nothing was recorded, or if any chunk of the law has no embedding
        (its chunks were rewritten since).
        """
        ...

    def write_embeddings(
        self,
        kanun_no: int,
        chunks: Sequence[EmbeddedArticleChunk],
        state: StoredEmbeddingState,
    ) -> None:
        """Set the embedding of every chunk of the law and record ``state``, in one transaction.

        ``chunks`` must be the law's stored chunks: as many as are stored, each
        matching a row on (madde_no, fikra_no) and ``metin_hash``, and no
        (madde_no, fikra_no) given twice. Otherwise, and if the write fails, nothing
        changes and ``StorageError`` is raised.
        """
        ...
