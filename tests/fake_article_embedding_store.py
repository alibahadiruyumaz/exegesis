"""An in-memory ArticleEmbeddingStore for tests (ADR-0006 "Test dublörleri").

It implements the real port and keeps no call record. ``set_chunks``, ``set_state``
and ``stored_embeddings`` are test helpers and not part of the port.
"""

from collections.abc import Sequence

from exegesis.ingestion.models import Chunk
from exegesis.ingestion.ports import EmbeddedArticleChunk, StorageError, StoredEmbeddingState

ChunkKey = tuple[str, int | None]


class FakeArticleEmbeddingStore:
    def __init__(self) -> None:
        self._states: dict[int, StoredEmbeddingState] = {}
        self._chunks: dict[int, dict[ChunkKey, Chunk]] = {}
        self._embeddings: dict[int, dict[ChunkKey, tuple[float, ...] | None]] = {}

    def set_chunks(self, kanun_no: int, chunks: Sequence[Chunk]) -> None:
        """Replace the law's chunks without embeddings; the recorded state stays."""
        self._chunks[kanun_no] = {(c.madde_no, c.fikra_no): c for c in chunks}
        self._embeddings[kanun_no] = dict.fromkeys(self._chunks[kanun_no])

    def set_state(self, kanun_no: int, state: StoredEmbeddingState) -> None:
        self._states[kanun_no] = state

    def stored_embeddings(self, kanun_no: int) -> dict[ChunkKey, tuple[float, ...] | None]:
        return dict(self._embeddings.get(kanun_no, {}))

    def stored_embedding_state(self, kanun_no: int) -> StoredEmbeddingState | None:
        if None in self._embeddings.get(kanun_no, {}).values():
            return None
        return self._states.get(kanun_no)

    def write_embeddings(
        self,
        kanun_no: int,
        chunks: Sequence[EmbeddedArticleChunk],
        state: StoredEmbeddingState,
    ) -> None:
        stored = self._chunks.get(kanun_no, {})
        if len(chunks) != len(stored):
            raise StorageError(f"{len(chunks)} chunks given, {len(stored)} stored")
        written: dict[ChunkKey, tuple[float, ...]] = {}
        for embedded in chunks:
            key = (embedded.chunk.madde_no, embedded.chunk.fikra_no)
            if key not in stored or stored[key].metin_hash != embedded.chunk.metin_hash:
                raise StorageError("a chunk does not match any stored chunk")
            if key in written:
                raise StorageError("a chunk is given twice")
            written[key] = embedded.embedding
        self._embeddings.setdefault(kanun_no, {}).update(written)
        self._states[kanun_no] = state
