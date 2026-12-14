"""``EmbeddedChunk`` and ``EmbeddedArticleChunk`` accept only a usable embedding.

Every store receives these objects, so a wrong length or a NaN/inf component is
stopped here, before anything reaches a database.
"""

import math

import pytest
from article_store_contract import chunks_of as article_chunks_of
from fixed_store_contract import LAW_A, chunks_of

from exegesis.ingestion.ports import (
    EMBEDDING_DIMENSION,
    EmbeddedArticleChunk,
    EmbeddedChunk,
    EmbeddingError,
)

VALID = (1.0,) + (0.0,) * (EMBEDDING_DIMENSION - 1)


def test_accepts_a_vector_with_the_schema_dimension() -> None:
    embedded = EmbeddedChunk(chunks_of(LAW_A)[0], VALID)

    assert len(embedded.embedding) == EMBEDDING_DIMENSION


@pytest.mark.parametrize("length", [0, EMBEDDING_DIMENSION - 1, EMBEDDING_DIMENSION + 1])
def test_rejects_a_vector_of_the_wrong_length(length: int) -> None:
    with pytest.raises(EmbeddingError, match="length"):
        EmbeddedChunk(chunks_of(LAW_A)[0], (1.0,) * length)


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
def test_rejects_a_non_finite_component(bad: float) -> None:
    vector = VALID[:5] + (bad,) + VALID[6:]

    with pytest.raises(EmbeddingError, match="non-finite"):
        EmbeddedChunk(chunks_of(LAW_A)[0], vector)


def test_keeps_the_chunk_and_the_embedding_it_was_built_with() -> None:
    chunk = chunks_of(LAW_A)[0]

    embedded = EmbeddedChunk(chunk, VALID)

    assert embedded.chunk == chunk
    assert embedded.embedding == VALID


@pytest.mark.parametrize(
    ("vector", "message"),
    [((1.0,) * (EMBEDDING_DIMENSION - 1), "length"), ((math.nan,) + VALID[1:], "non-finite")],
)
def test_article_chunk_rejects_an_unusable_vector(vector: tuple[float, ...], message: str) -> None:
    with pytest.raises(EmbeddingError, match=message):
        EmbeddedArticleChunk(article_chunks_of(LAW_A)[0], vector)
