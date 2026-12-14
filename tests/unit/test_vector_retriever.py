"""``VectorRetriever`` with an in-memory search and a fake embedder (no database, no model)."""

import pytest
from embedder_doubles import FailingEmbedder, FixedVectorsEmbedder
from fake_chunk_search import FakeChunkSearch
from fake_embedder import FakeEmbedder
from search_contract import LAW_A, LAW_B, SeedChunk, vector

from exegesis.ingestion.ports import Embedder, EmbeddingError, EmbeddingIdentity
from exegesis.retrieval.ports import RetrievalError
from exegesis.retrieval.vector import VectorRetriever

CURRENT = FakeEmbedder().identity
OTHER_MODEL = EmbeddingIdentity("other-model", CURRENT.revision)
OTHER_REVISION = EmbeddingIdentity(CURRENT.model, "2")
QUESTION = "mor kitap rafı"
MISMATCH = "another embedding model or revision"
HOW_TO_INDEX = "ingest with --chunking fixed or --embed-articles"


def seed(text: str, *madde_nolar: str) -> SeedChunk:
    return SeedChunk(madde_nolar, FakeEmbedder().embed([text])[0])


def indexed(*texts: str, identity: EmbeddingIdentity | None = CURRENT) -> FakeChunkSearch:
    search = FakeChunkSearch()
    search.add_law(LAW_A, [seed(text, "1") for text in texts], identity)
    return search


def retriever(search: FakeChunkSearch, embedder: Embedder | None = None) -> VectorRetriever:
    return VectorRetriever(search, embedder or FakeEmbedder())


def test_returns_the_nearest_chunk_first() -> None:
    search = indexed("yeşil defter dolabı", "mor kitap rafı düzeni")

    found = retriever(search).retrieve(QUESTION, k=5)

    assert [chunk.sira for chunk in found] == [1, 0]


def test_returns_at_most_k_chunks() -> None:
    found = retriever(indexed("mor", "kitap", "rafı")).retrieve(QUESTION, k=2)

    assert len(found) == 2


@pytest.mark.parametrize("k", [0, -1])
def test_rejects_k_below_one(k: int) -> None:
    with pytest.raises(ValueError, match="k must be at least 1"):
        retriever(indexed("mor")).retrieve(QUESTION, k=k)


def test_refuses_an_index_built_with_another_model() -> None:
    with pytest.raises(RetrievalError, match=MISMATCH):
        retriever(indexed("mor", identity=OTHER_MODEL)).retrieve(QUESTION, k=5)


def test_refuses_an_index_built_with_another_revision() -> None:
    with pytest.raises(RetrievalError, match=MISMATCH):
        retriever(indexed("mor", identity=OTHER_REVISION)).retrieve(QUESTION, k=5)


def test_refuses_when_only_one_law_differs() -> None:
    search = indexed("mor")
    search.add_law(LAW_B, [seed("kitap", "2")], OTHER_REVISION)

    with pytest.raises(RetrievalError, match=MISMATCH):
        retriever(search).retrieve(QUESTION, k=5)


def test_refuses_a_law_without_an_embedding_identity() -> None:
    with pytest.raises(RetrievalError, match=MISMATCH):
        retriever(indexed("mor", identity=None)).retrieve(QUESTION, k=5)


def test_refuses_an_empty_index() -> None:
    with pytest.raises(RetrievalError, match="nothing is indexed"):
        retriever(FakeChunkSearch()).retrieve(QUESTION, k=5)


@pytest.mark.parametrize(
    "search", [FakeChunkSearch(), indexed("mor", identity=OTHER_MODEL)], ids=["empty", "mismatch"]
)
def test_refusal_names_both_ways_to_index(search: FakeChunkSearch) -> None:
    with pytest.raises(RetrievalError, match=HOW_TO_INDEX):
        retriever(search).retrieve(QUESTION, k=5)


def test_does_not_embed_the_question_when_it_refuses() -> None:
    # FailingEmbedder raises EmbeddingError if it is asked to embed anything.
    search = indexed("mor", identity=OTHER_MODEL)

    with pytest.raises(RetrievalError):
        retriever(search, FailingEmbedder()).retrieve(QUESTION, k=5)


def test_passes_an_embedding_error_through() -> None:
    with pytest.raises(EmbeddingError):
        retriever(indexed("mor"), FailingEmbedder()).retrieve(QUESTION, k=5)


@pytest.mark.parametrize("vectors", [[], [vector(1.0, 0.0), vector(0.0, 1.0)]], ids=["none", "two"])
def test_fails_unless_the_embedder_returns_exactly_one_vector(
    vectors: list[tuple[float, ...]],
) -> None:
    with pytest.raises(EmbeddingError):
        retriever(indexed("mor"), FixedVectorsEmbedder(vectors)).retrieve(QUESTION, k=5)


def test_keeps_the_law_number_of_a_chunk_without_articles() -> None:
    search = FakeChunkSearch()
    search.add_law(LAW_B, [seed("mor")], CURRENT)

    found = retriever(search).retrieve(QUESTION, k=5)

    assert [(chunk.kanun_no, chunk.articles) for chunk in found] == [(LAW_B, ())]
