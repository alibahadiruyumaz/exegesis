"""An in-memory PassageSource for tests (ADR-0006 "Test dublörleri").

It implements the real port and keeps no call record.
"""

from collections.abc import Mapping, Sequence

from exegesis.generation.models import Passage
from exegesis.retrieval.ports import RetrievedChunk


class FakePassageSource:
    """Looks texts up by ``(kanun_no, sira)``."""

    def __init__(self, texts: Mapping[tuple[int, int], str]) -> None:
        self._texts = dict(texts)

    def passages(self, chunks: Sequence[RetrievedChunk]) -> list[Passage]:
        found: list[Passage] = []
        for chunk in chunks:
            key = (chunk.kanun_no, chunk.sira)
            if key not in self._texts:
                raise LookupError(f"unknown chunk: law {chunk.kanun_no}, sira {chunk.sira}")
            found.append(Passage(chunk.kanun_no, chunk.articles, self._texts[key]))
        return found
