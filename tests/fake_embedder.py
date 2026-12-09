"""An in-memory Embedder for tests (ADR-0006 "Test dublörleri").

It implements the real port and keeps no call record. Words are hashed into
buckets, so texts that share words get nearby vectors and a retriever test can
check ranking without a model.
"""

import hashlib
import math
from collections.abc import Sequence

from exegesis.ingestion.ports import EMBEDDING_DIMENSION, EmbeddingIdentity


class FakeEmbedder:
    """Bag-of-words feature hashing, L2-normalized. Deterministic across processes."""

    @property
    def identity(self) -> EmbeddingIdentity:
        return EmbeddingIdentity("fake-hash-embedder", "1")

    def embed(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        return [self._embed_one(text) for text in texts]

    @staticmethod
    def _embed_one(text: str) -> tuple[float, ...]:
        # sha256, not hash(): hash() of a str changes with PYTHONHASHSEED.
        counts = [0.0] * EMBEDDING_DIMENSION
        for word in text.split() or [""]:
            digest = hashlib.sha256(word.encode("utf-8")).digest()
            counts[int.from_bytes(digest[:4], "big") % EMBEDDING_DIMENSION] += 1.0
        length = math.sqrt(sum(c * c for c in counts))
        return tuple(c / length for c in counts)
