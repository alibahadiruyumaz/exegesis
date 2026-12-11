"""An in-memory FixedChunkStore for tests (ADR-0006 "Test dublörleri").

It implements the real port and keeps no call record. ``stored_chunks`` and
``stored_embeddings`` are test helpers and not part of the port.
"""

from collections.abc import Sequence

from exegesis.ingestion.fixed_chunker import FixedChunk
from exegesis.ingestion.ports import EmbeddedChunk, StorageError, StoredFixedState


class FakeFixedChunkStore:
    def __init__(self) -> None:
        self._states: dict[int, StoredFixedState] = {}
        self._chunks: dict[int, list[EmbeddedChunk]] = {}

    def stored_fixed_state(self, kanun_no: int) -> StoredFixedState | None:
        return self._states.get(kanun_no)

    def replace_fixed_chunks(
        self, kanun_no: int, chunks: Sequence[EmbeddedChunk], state: StoredFixedState
    ) -> None:
        if (state.embedding_model is None) != (state.embedding_revision is None):
            raise StorageError("embedding model and revision must be set together")
        if state.embedding_model is None:
            raise StorageError("the embedding identity is required")
        self._states[kanun_no] = state
        self._chunks[kanun_no] = list(chunks)

    def stored_chunks(self, kanun_no: int) -> list[FixedChunk]:
        return [embedded.chunk for embedded in self._chunks.get(kanun_no, [])]

    def stored_embeddings(self, kanun_no: int) -> list[tuple[float, ...]]:
        return [embedded.embedding for embedded in self._chunks.get(kanun_no, [])]
