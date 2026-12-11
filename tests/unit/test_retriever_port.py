from exegesis.retrieval.ports import RetrievedChunk


def test_retrieved_chunk_can_carry_several_articles() -> None:
    chunk = RetrievedChunk(kanun_no=4857, sira=0, articles=((4857, "17"), (4857, "18")), score=0.0)

    assert chunk.articles == ((4857, "17"), (4857, "18"))
