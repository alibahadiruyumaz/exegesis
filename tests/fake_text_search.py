"""An in-memory TextSearch for tests (ADR-0006 "Test dublörleri").

It implements the real port and keeps no call record. A term is a lowercased
word, taken as written (no suffixes, no stopwords); the score is the number of
the question's distinct words the chunk holds.
"""

import re
from collections.abc import Sequence

from exegesis.retrieval.ports import RetrievedChunk


def _words(text: str) -> frozenset[str]:
    return frozenset(re.findall(r"\w+", text.lower()))


class FakeTextSearch:
    def __init__(self) -> None:
        self._laws: dict[int, tuple[tuple[str, str], ...]] = {}

    def add_law(self, kanun_no: int, chunks: Sequence[tuple[str, str]]) -> None:
        self._laws[kanun_no] = tuple(chunks)

    def matching(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        asked = _words(question)
        found = [
            RetrievedChunk(
                kanun_no=kanun_no,
                sira=sira,
                articles=((kanun_no, madde_no),),
                score=float(len(asked & _words(metin))),
            )
            for kanun_no, chunks in self._laws.items()
            for sira, (madde_no, metin) in enumerate(chunks)
            if asked & _words(metin)
        ]
        found.sort(key=lambda chunk: (-chunk.score, chunk.kanun_no, chunk.sira))
        return found[:k]
