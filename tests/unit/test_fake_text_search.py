"""The in-memory ``TextSearch`` fake honours the port.

The expectations are shared with the PostgreSQL search (tests/text_search_contract.py).
"""

import pytest
from fake_text_search import FakeTextSearch
from text_search_contract import (
    check_counts_the_position_over_all_chunks_of_the_law,
    check_no_shared_word_gives_nothing,
    check_nothing_indexed_gives_nothing,
    check_orders_ties_by_law_then_position,
    check_pairs_the_article_with_the_law,
    check_ranks_more_matching_words_first_with_its_score,
    check_returns_at_most_k,
    check_returns_chunks_holding_any_word_of_the_question,
)


@pytest.fixture
def harness() -> FakeTextSearch:
    return FakeTextSearch()


def test_returns_chunks_holding_any_word_of_the_question(harness: FakeTextSearch) -> None:
    check_returns_chunks_holding_any_word_of_the_question(harness)


def test_ranks_more_matching_words_first_with_its_score(harness: FakeTextSearch) -> None:
    check_ranks_more_matching_words_first_with_its_score(harness)


def test_orders_ties_by_law_then_position(harness: FakeTextSearch) -> None:
    check_orders_ties_by_law_then_position(harness)


def test_counts_the_position_over_all_chunks_of_the_law(harness: FakeTextSearch) -> None:
    check_counts_the_position_over_all_chunks_of_the_law(harness)


def test_returns_only_k_matches_when_more_chunks_match(harness: FakeTextSearch) -> None:
    check_returns_at_most_k(harness)


def test_pairs_the_article_with_the_law(harness: FakeTextSearch) -> None:
    check_pairs_the_article_with_the_law(harness)


def test_no_shared_word_gives_nothing(harness: FakeTextSearch) -> None:
    check_no_shared_word_gives_nothing(harness)


def test_nothing_indexed_gives_nothing(harness: FakeTextSearch) -> None:
    check_nothing_indexed_gives_nothing(harness)
