"""An in-memory FixedChunkSearch for tests (ADR-0006 "Test dublörleri").

It implements the real port and keeps no call record. Embeddings are unit
vectors, so their dot product is the cosine similarity.
"""

from collections.abc import Sequence

from search_contract import SeedChunk

from exegesis.ingestion.ports import EmbeddingIdentity
from exegesis.retrieval.ports import RetrievedChunk


class FakeChunkSearch:
    def __init__(self) -> None:
        self._laws: dict[int, tuple[EmbeddingIdentity | None, tuple[SeedChunk, ...]]] = {}

    def add_law(
        self, kanun_no: int, chunks: Sequence[SeedChunk], identity: EmbeddingIdentity | None
    ) -> None:
        self._laws[kanun_no] = (identity, tuple(chunks))

    def stored_identities(self) -> frozenset[EmbeddingIdentity | None]:
        return frozenset(identity for identity, chunks in self._laws.values() if chunks)

    def nearest(self, embedding: tuple[float, ...], k: int) -> Sequence[RetrievedChunk]:
        found = [
            RetrievedChunk(
                kanun_no=kanun_no,
                sira=sira,
                articles=tuple((kanun_no, madde_no) for madde_no in chunk.madde_nolar),
                score=sum(a * b for a, b in zip(embedding, chunk.embedding, strict=True)),
            )
            for kanun_no, (_, chunks) in self._laws.items()
            for sira, chunk in enumerate(chunks)
            if chunk.embedding is not None
        ]
        found.sort(key=lambda chunk: (-chunk.score, chunk.kanun_no, chunk.sira))
        return found[:k]
