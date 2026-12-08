from exegesis.retrieval.ports import RetrievedChunk


def test_retrieved_chunk_can_carry_several_articles() -> None:
    chunk = RetrievedChunk(articles=((4857, "17"), (4857, "18")))

    assert chunk.articles == ((4857, "17"), (4857, "18"))
