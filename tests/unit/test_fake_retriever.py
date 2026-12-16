from fake_retriever import FakeRetriever

from exegesis.retrieval.ports import RetrievedChunk, Retriever


def test_returns_the_given_chunks_in_the_given_order() -> None:
    chunks = [
        RetrievedChunk(kanun_no=4857, sira=0, articles=((4857, "17"),), score=0.9),
        RetrievedChunk(kanun_no=6698, sira=3, articles=((6698, "5"),), score=0.4),
    ]
    retriever: Retriever = FakeRetriever(chunks)

    assert retriever.retrieve("soru", 5) == chunks


def test_returns_an_empty_list_when_given_no_chunks() -> None:
    retriever: Retriever = FakeRetriever([])

    assert retriever.retrieve("soru", 5) == []
