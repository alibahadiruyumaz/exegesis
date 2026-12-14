"""The in-memory ``ArticleEmbeddingStore`` fake honours the port.

The expectations are shared with the PostgreSQL store (tests/article_store_contract.py).
"""

import pytest
from article_store_contract import (
    Harness,
    check_returns_nothing_for_a_law_never_embedded,
    check_state_is_gone_when_the_chunks_were_rewritten,
    check_write_is_rejected_when_a_chunk_is_given_twice,
    check_write_is_rejected_when_a_chunk_key_is_not_stored,
    check_write_is_rejected_when_a_chunk_text_differs,
    check_write_is_rejected_when_a_stored_chunk_is_not_given,
    check_write_leaves_the_other_law_alone,
    check_write_stores_each_embedding_on_its_chunk_and_the_state,
)
from fake_article_embedding_store import FakeArticleEmbeddingStore


@pytest.fixture
def harness() -> Harness:
    store = FakeArticleEmbeddingStore()
    return Harness(store=store, seed=store.set_chunks, embeddings=store.stored_embeddings)


def test_returns_nothing_for_a_law_never_embedded(harness: Harness) -> None:
    check_returns_nothing_for_a_law_never_embedded(harness)


def test_write_stores_each_embedding_on_its_chunk_and_the_state(harness: Harness) -> None:
    check_write_stores_each_embedding_on_its_chunk_and_the_state(harness)


def test_state_is_gone_when_the_chunks_were_rewritten(harness: Harness) -> None:
    check_state_is_gone_when_the_chunks_were_rewritten(harness)


def test_write_is_rejected_when_a_stored_chunk_is_not_given(harness: Harness) -> None:
    check_write_is_rejected_when_a_stored_chunk_is_not_given(harness)


def test_write_is_rejected_when_a_chunk_is_given_twice(harness: Harness) -> None:
    check_write_is_rejected_when_a_chunk_is_given_twice(harness)


def test_write_is_rejected_when_a_chunk_key_is_not_stored(harness: Harness) -> None:
    check_write_is_rejected_when_a_chunk_key_is_not_stored(harness)


def test_write_is_rejected_when_a_chunk_text_differs(harness: Harness) -> None:
    check_write_is_rejected_when_a_chunk_text_differs(harness)


def test_write_leaves_the_other_law_alone(harness: Harness) -> None:
    check_write_leaves_the_other_law_alone(harness)
