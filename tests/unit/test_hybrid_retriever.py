"""``HybridRetriever`` over a real ``VectorRetriever`` and in-memory ports (no database, no model).

The two fakes are filled separately, so each test sets a chunk's rank in the
vector list and in the full-text list on its own. A chunk is ``(kanun_no, sira)``.
"""

import math
from collections.abc import Sequence

import pytest
from embedder_doubles import FailingEmbedder, FixedVectorsEmbedder
from fake_chunk_search import FakeChunkSearch
from fake_embedder import FakeEmbedder
from fake_text_search import FakeTextSearch
from search_contract import LAW_A, LAW_B, SeedChunk, vector

from exegesis.ingestion.ports import Embedder
from exegesis.retrieval.hybrid import HybridRetriever
from exegesis.retrieval.ports import RetrievalError, RetrievedChunk, TextSearch
from exegesis.retrieval.vector import VectorRetriever

CURRENT = FakeEmbedder().identity
QUESTION = "mor kitap"
BOTH_WORDS = "mor kitap"
ONE_WORD = "mor"
NO_WORD = "defter"


class FailingTextSearch:
    """A ``TextSearch`` that cannot be used."""

    def matching(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        raise RuntimeError("the text search is not available")


def nearest_first(count: int) -> FakeChunkSearch:
    """Index ``count`` chunks of LAW_A whose vector rank is ``sira + 1``."""
    search = FakeChunkSearch()
    chunks = [SeedChunk(("1",), vector(math.cos(i / 100), math.sin(i / 100))) for i in range(count)]
    search.add_law(LAW_A, chunks, CURRENT)
    return search


def texts(law_a: Sequence[str], law_b: Sequence[str] = ()) -> FakeTextSearch:
    search = FakeTextSearch()
    search.add_law(LAW_A, [("1", text) for text in law_a])
    search.add_law(LAW_B, [("2", text) for text in law_b])
    return search


def hybrid(
    search: FakeChunkSearch, text: TextSearch, embedder: Embedder | None = None
) -> HybridRetriever:
    embedder = embedder or FixedVectorsEmbedder([vector(1.0, 0.0)])
    return HybridRetriever(VectorRetriever(search, embedder), text)


def keys(found: Sequence[RetrievedChunk]) -> list[tuple[int, int]]:
    return [(chunk.kanun_no, chunk.sira) for chunk in found]


def test_ranks_a_chunk_second_in_both_lists_above_both_first_ones() -> None:
    text = texts([NO_WORD, ONE_WORD], law_b=[BOTH_WORDS])

    found = hybrid(nearest_first(2), text).retrieve(QUESTION, k=1)

    assert keys(found) == [(LAW_A, 1)]


def test_scores_a_chunk_by_its_ranks_with_the_constant_60() -> None:
    found = hybrid(nearest_first(2), texts([NO_WORD, ONE_WORD])).retrieve(QUESTION, k=1)

    assert found[0].score == pytest.approx(1 / 62 + 1 / 61)


@pytest.mark.parametrize(("vector_rank", "winner"), [(20, 19), (21, 0)])
def test_reads_twenty_candidates_of_the_vector_list(vector_rank: int, winner: int) -> None:
    target = vector_rank - 1
    text = texts([NO_WORD] * target + [ONE_WORD])

    found = hybrid(nearest_first(25), text).retrieve(QUESTION, k=1)

    assert keys(found) == [(LAW_A, winner)]


@pytest.mark.parametrize(("text_rank", "winner"), [(20, 1), (21, 0)])
def test_reads_twenty_candidates_of_the_text_list(text_rank: int, winner: int) -> None:
    text = texts([NO_WORD, ONE_WORD], law_b=[BOTH_WORDS] * (text_rank - 1))

    found = hybrid(nearest_first(2), text).retrieve(QUESTION, k=1)

    assert keys(found) == [(LAW_A, winner)]


def test_keeps_the_vector_order_when_the_text_search_finds_nothing() -> None:
    found = hybrid(nearest_first(3), texts([NO_WORD] * 3)).retrieve(QUESTION, k=5)

    assert keys(found) == [(LAW_A, 0), (LAW_A, 1), (LAW_A, 2)]


def test_returns_at_most_k_chunks() -> None:
    found = hybrid(nearest_first(3), texts([ONE_WORD] * 3)).retrieve(QUESTION, k=2)

    assert len(found) == 2


@pytest.mark.parametrize("k", [0, -1])
def test_rejects_k_below_one_before_embedding(k: int) -> None:
    # FailingEmbedder raises EmbeddingError if it is asked to embed anything.
    retriever = hybrid(nearest_first(1), texts([ONE_WORD]), FailingEmbedder())

    with pytest.raises(ValueError, match="k must be at least 1"):
        retriever.retrieve(QUESTION, k=k)


def test_refuses_a_half_embedded_index_although_the_text_matches() -> None:
    search = FakeChunkSearch()
    # None is how the port reports a law the index holds only partly embedded.
    search.add_law(LAW_A, [SeedChunk(("1",), vector(1.0, 0.0)), SeedChunk(("1",), None)], None)

    with pytest.raises(RetrievalError):
        hybrid(search, texts([ONE_WORD, ONE_WORD])).retrieve(QUESTION, k=5)


def test_passes_a_text_search_error_through_without_vector_only_results() -> None:
    with pytest.raises(RuntimeError, match="the text search is not available"):
        hybrid(nearest_first(3), FailingTextSearch()).retrieve(QUESTION, k=5)
