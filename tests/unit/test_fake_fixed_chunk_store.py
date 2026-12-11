"""The in-memory ``FixedChunkStore`` fake honours the port.

The expectations are shared with the PostgreSQL store (tests/fixed_store_contract.py).
"""

import pytest
from fake_fixed_chunk_store import FakeFixedChunkStore
from fixed_store_contract import (
    Harness,
    as_stored,
    check_a_chunk_touching_no_article_keeps_an_empty_article_list,
    check_embedding_identity_is_reported_when_both_parts_are_set,
    check_embeddings_are_stored_with_their_chunks,
    check_half_filled_embedding_identity_is_rejected,
    check_replace_keeps_chunks_in_order_with_their_articles,
    check_replace_removes_the_previous_chunks_of_that_law_only,
    check_replace_with_no_chunks_still_stores_the_state,
    check_replace_without_an_embedding_identity_is_rejected,
    check_returns_nothing_for_a_law_never_stored,
    check_state_is_reported_after_replace,
)


@pytest.fixture
def harness() -> Harness:
    store = FakeFixedChunkStore()
    return Harness(
        store=store,
        add_law=lambda kanun_no: None,  # the fake has no law table, so no foreign key
        chunks=lambda kanun_no: [as_stored(chunk) for chunk in store.stored_chunks(kanun_no)],
        embeddings=store.stored_embeddings,
    )


def test_returns_nothing_for_a_law_never_stored(harness: Harness) -> None:
    check_returns_nothing_for_a_law_never_stored(harness)


def test_state_is_reported_after_replace(harness: Harness) -> None:
    check_state_is_reported_after_replace(harness)


def test_embedding_identity_is_reported_when_both_parts_are_set(harness: Harness) -> None:
    check_embedding_identity_is_reported_when_both_parts_are_set(harness)


def test_half_filled_embedding_identity_is_rejected(harness: Harness) -> None:
    check_half_filled_embedding_identity_is_rejected(harness)


def test_replace_without_an_embedding_identity_is_rejected(harness: Harness) -> None:
    check_replace_without_an_embedding_identity_is_rejected(harness)


def test_embeddings_are_stored_with_their_chunks(harness: Harness) -> None:
    check_embeddings_are_stored_with_their_chunks(harness)


def test_replace_keeps_chunks_in_order_with_their_articles(harness: Harness) -> None:
    check_replace_keeps_chunks_in_order_with_their_articles(harness)


def test_replace_removes_the_previous_chunks_of_that_law_only(harness: Harness) -> None:
    check_replace_removes_the_previous_chunks_of_that_law_only(harness)


def test_replace_with_no_chunks_still_stores_the_state(harness: Harness) -> None:
    check_replace_with_no_chunks_still_stores_the_state(harness)


def test_a_chunk_touching_no_article_keeps_an_empty_article_list(harness: Harness) -> None:
    check_a_chunk_touching_no_article_keeps_an_empty_article_list(harness)
