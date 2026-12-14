"""Shared expectations for every ``TextSearch``: the in-memory fake and PostgreSQL.

The fake is tested in tests/unit and the PostgreSQL search in tests/integration
(see tests/fixed_store_contract.py for why); both run these checks. The words
used here are written the same way in the question and in the chunks: suffixes,
stopwords and length are up to each adapter and are not part of the contract.
This module has no ``test_`` functions, so pytest never collects it.
"""

from collections.abc import Sequence
from typing import Protocol

from exegesis.retrieval.ports import TextSearch

LAW_A = 4857
LAW_B = 6698


class TextHarness(TextSearch, Protocol):
    def add_law(self, kanun_no: int, chunks: Sequence[tuple[str, str]]) -> None:
        """Store a law's ``(madde_no, metin)`` chunks in document order."""
        ...


def _numbered(*texts: str) -> list[tuple[str, str]]:
    return [(str(number), metin) for number, metin in enumerate(texts, start=1)]


def check_returns_chunks_holding_any_word_of_the_question(h: TextHarness) -> None:
    h.add_law(LAW_A, _numbered("kitap", "ceza", "raf"))

    found = h.matching("kitap raf", 5)

    assert sorted(chunk.sira for chunk in found) == [0, 2]


def check_ranks_more_matching_words_first_with_its_score(h: TextHarness) -> None:
    h.add_law(LAW_A, _numbered("kitap süre ceza", "kitap raf ceza"))

    found = h.matching("kitap raf", 5)

    assert [chunk.sira for chunk in found] == [1, 0]
    assert found[0].score > found[1].score > 0


def check_orders_ties_by_law_then_position(h: TextHarness) -> None:
    # LAW_B is added first, so insertion order would give the wrong answer.
    h.add_law(LAW_B, _numbered("kitap"))
    h.add_law(LAW_A, _numbered("kitap", "kitap"))

    found = h.matching("kitap", 5)

    assert [(chunk.kanun_no, chunk.sira) for chunk in found] == [
        (LAW_A, 0),
        (LAW_A, 1),
        (LAW_B, 0),
    ]


def check_counts_the_position_over_all_chunks_of_the_law(h: TextHarness) -> None:
    h.add_law(LAW_A, _numbered("ceza", "süre", "kitap"))
    h.add_law(LAW_B, _numbered("ceza", "raf"))

    found = h.matching("kitap raf", 5)

    assert sorted((chunk.kanun_no, chunk.sira) for chunk in found) == [(LAW_A, 2), (LAW_B, 1)]


def check_returns_at_most_k(h: TextHarness) -> None:
    h.add_law(LAW_A, _numbered("kitap ceza süre", "kitap raf ceza", "ceza süre ödünç"))

    assert [chunk.sira for chunk in h.matching("kitap raf", 1)] == [1]


def check_pairs_the_article_with_the_law(h: TextHarness) -> None:
    h.add_law(LAW_B, [("17/A", "kitap")])

    [found] = h.matching("kitap", 5)

    assert (found.kanun_no, found.articles) == (LAW_B, ((LAW_B, "17/A"),))


def check_no_shared_word_gives_nothing(h: TextHarness) -> None:
    h.add_law(LAW_A, _numbered("kitap", "raf"))

    assert list(h.matching("ceza", 5)) == []


def check_nothing_indexed_gives_nothing(h: TextHarness) -> None:
    assert list(h.matching("kitap", 5)) == []
