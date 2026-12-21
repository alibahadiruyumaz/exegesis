"""The in-memory ``ChunkSearch`` fake honours the port.

The expectations are shared with the PostgreSQL search (tests/search_contract.py).
"""

import pytest
from fake_chunk_search import FakeChunkSearch
from search_contract import (
    check_ignores_the_identity_of_a_law_without_chunks,
    check_leaves_out_chunks_without_an_embedding,
    check_nothing_indexed_gives_nothing,
    check_orders_ties_by_law_then_position,
    check_pairs_articles_with_the_law,
    check_pairs_one_article_with_the_law,
    check_reports_the_identity_of_every_law_with_chunks,
    check_returns_at_most_k,
    check_returns_the_most_similar_first_with_its_score,
)


@pytest.fixture
def harness() -> FakeChunkSearch:
    return FakeChunkSearch()


def test_returns_the_most_similar_first_with_its_score(harness: FakeChunkSearch) -> None:
    check_returns_the_most_similar_first_with_its_score(harness)


def test_orders_ties_by_law_then_position(harness: FakeChunkSearch) -> None:
    check_orders_ties_by_law_then_position(harness)


def test_returns_only_the_k_nearest_chunks_when_more_are_stored(harness: FakeChunkSearch) -> None:
    check_returns_at_most_k(harness)


def test_leaves_out_chunks_without_an_embedding(harness: FakeChunkSearch) -> None:
    check_leaves_out_chunks_without_an_embedding(harness)


def test_pairs_one_article_with_the_law(harness: FakeChunkSearch) -> None:
    check_pairs_one_article_with_the_law(harness)


def test_pairs_articles_with_the_law(harness: FakeChunkSearch) -> None:
    check_pairs_articles_with_the_law(harness)


def test_reports_the_identity_of_every_law_with_chunks(harness: FakeChunkSearch) -> None:
    check_reports_the_identity_of_every_law_with_chunks(harness)


def test_ignores_the_identity_of_a_law_without_chunks(harness: FakeChunkSearch) -> None:
    check_ignores_the_identity_of_a_law_without_chunks(harness)


def test_nothing_indexed_gives_nothing(harness: FakeChunkSearch) -> None:
    check_nothing_indexed_gives_nothing(harness)
