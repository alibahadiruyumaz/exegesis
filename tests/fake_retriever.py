"""An in-memory Retriever for tests (ADR-0006 "Test dublörleri").

It implements the real port and keeps no call record. It returns the given chunks
for any question and does not cut them to ``k``.
"""

from collections.abc import Sequence

from exegesis.retrieval.ports import RetrievedChunk


class FakeRetriever:
    def __init__(self, chunks: Sequence[RetrievedChunk]) -> None:
        self._chunks = list(chunks)

    def retrieve(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        return list(self._chunks)
