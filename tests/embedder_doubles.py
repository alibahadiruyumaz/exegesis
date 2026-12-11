"""Stand-in embedders for tests that need a failing or odd ``Embedder``.

Like every stand-in here (acceptance 17) they only return a value or raise an
error; none keeps a call record. ``FakeEmbedder`` (tests/fake_embedder.py) is the
working one; these are variations of it.
"""

from collections.abc import Sequence

from fake_embedder import FakeEmbedder

from exegesis.ingestion.ports import EmbeddingError, EmbeddingIdentity


class FailingEmbedder:
    """An embedder that cannot be used; its identity is the fake's unless given."""

    def __init__(self, identity: EmbeddingIdentity | None = None) -> None:
        self._identity = identity or FakeEmbedder().identity

    @property
    def identity(self) -> EmbeddingIdentity:
        return self._identity

    def embed(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        raise EmbeddingError("the embedder is not available")


class IdentifiedEmbedder(FakeEmbedder):
    """The fake's vectors under another model name or revision."""

    def __init__(self, model: str = "fake-hash-embedder", revision: str = "1") -> None:
        self._identified = EmbeddingIdentity(model, revision)

    @property
    def identity(self) -> EmbeddingIdentity:
        return self._identified


class FixedVectorsEmbedder:
    """Returns the given vectors whatever the texts are (wrong count, bad values)."""

    def __init__(self, vectors: Sequence[tuple[float, ...]]) -> None:
        self._vectors = list(vectors)

    @property
    def identity(self) -> EmbeddingIdentity:
        return FakeEmbedder().identity

    def embed(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        return list(self._vectors)
