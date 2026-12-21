"""Full-text search against a real PostgreSQL test database.

Shared expectations (tests/text_search_contract.py) first, then what only the
PostgreSQL search promises: the Turkish configuration, the question as plain
text, length normalisation and the same positions as the vector search.
"""

from collections.abc import Sequence
from datetime import date

import psycopg
import pytest
from article_store_contract import chunks_of, embedded, make_state, one_hot
from fixed_store_contract import HASH
from integration.db_guard import SecretUrl
from integration.law_rows import add_law as add_law_row
from text_search_contract import (
    LAW_A,
    LAW_B,
    check_counts_the_position_over_all_chunks_of_the_law,
    check_no_shared_word_gives_nothing,
    check_nothing_indexed_gives_nothing,
    check_orders_ties_by_law_then_position,
    check_pairs_the_article_with_the_law,
    check_ranks_more_matching_words_first_with_its_score,
    check_returns_at_most_k,
    check_returns_chunks_holding_any_word_of_the_question,
)

from exegesis.infrastructure.postgres import (
    ChunkIndex,
    PgVectorSearch,
    PostgresArticleEmbeddingStore,
    PostgresChunkStore,
    PostgresTextSearch,
    connect,
)
from exegesis.ingestion.models import LawSource
from exegesis.ingestion.ports import StorageError

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

_INSERT_CHUNK = """
INSERT INTO chunks (kanun_no, madde_no, metin, metin_hash) VALUES (%s, %s, %s, %s)
"""


class PostgresTextHarness(PostgresTextSearch):
    """The search under test plus the seeding the port does not offer."""

    def __init__(self, conn: Connection) -> None:
        super().__init__(conn)
        self._seed_conn = conn

    def add_law(self, kanun_no: int, chunks: Sequence[tuple[str, str]]) -> None:
        with self._seed_conn.transaction(), self._seed_conn.cursor() as cur:
            add_law_row(self._seed_conn, kanun_no)
            cur.executemany(
                _INSERT_CHUNK,
                [(kanun_no, madde_no, metin, HASH) for madde_no, metin in chunks],
            )


@pytest.fixture
def harness(conn: Connection) -> PostgresTextHarness:
    return PostgresTextHarness(conn)


def test_returns_chunks_holding_any_word_of_the_question(harness: PostgresTextHarness) -> None:
    check_returns_chunks_holding_any_word_of_the_question(harness)


def test_ranks_more_matching_words_first_with_its_score(harness: PostgresTextHarness) -> None:
    check_ranks_more_matching_words_first_with_its_score(harness)


def test_orders_ties_by_law_then_position(harness: PostgresTextHarness) -> None:
    check_orders_ties_by_law_then_position(harness)


def test_counts_the_position_over_all_chunks_of_the_law(harness: PostgresTextHarness) -> None:
    check_counts_the_position_over_all_chunks_of_the_law(harness)


def test_returns_only_k_matches_when_more_chunks_match(harness: PostgresTextHarness) -> None:
    check_returns_at_most_k(harness)


def test_pairs_the_article_with_the_law(harness: PostgresTextHarness) -> None:
    check_pairs_the_article_with_the_law(harness)


def test_no_shared_word_gives_nothing(harness: PostgresTextHarness) -> None:
    check_no_shared_word_gives_nothing(harness)


def test_nothing_indexed_gives_nothing(harness: PostgresTextHarness) -> None:
    check_nothing_indexed_gives_nothing(harness)


def test_matches_another_suffixed_form_of_a_turkish_word(harness: PostgresTextHarness) -> None:
    harness.add_law(LAW_A, [("1", "işçiler")])

    assert [chunk.sira for chunk in harness.matching("işçinin", 5)] == [0]


@pytest.mark.parametrize("question", ["ve bu ile için", "", "?! ..."])
def test_a_question_without_search_terms_gives_nothing(
    harness: PostgresTextHarness, question: str
) -> None:
    harness.add_law(LAW_A, [("1", "ve bu ile için kitap")])

    assert list(harness.matching(question, 5)) == []


@pytest.mark.parametrize(
    "question",
    [
        "kitap & !raf",
        "kitap <-> raf:*",
        "kitap' | 'raf') OR 1=1; --",
        'kitap "raf" \\ \\\\ %s',
        "kitap raf http://a.com/x?p=1&q=2",
    ],
)
def test_operators_quotes_and_backslashes_are_plain_text(
    harness: PostgresTextHarness, question: str
) -> None:
    harness.add_law(LAW_A, [("1", "kitap"), ("2", "raf"), ("3", "ceza")])

    assert sorted(chunk.sira for chunk in harness.matching(question, 5)) == [0, 1]


def test_ranks_the_shorter_of_two_equal_matches_first(harness: PostgresTextHarness) -> None:
    # The longer one comes first in the law, so equal scores would put it first.
    harness.add_law(LAW_A, [("1", "kitap süre ceza üye ödünç süre ceza"), ("2", "kitap")])

    assert [chunk.sira for chunk in harness.matching("kitap", 5)] == [1, 0]


def test_orders_more_ties_than_k_by_law_then_position(harness: PostgresTextHarness) -> None:
    # With three chunks the rows arrive in order anyway; a top-k sort of many
    # equal scores does not keep that order unless the query asks for it.
    harness.add_law(LAW_B, [(str(number), "kitap") for number in range(20)])
    harness.add_law(LAW_A, [(str(number), "kitap") for number in range(20)])

    found = harness.matching("kitap", 3)

    assert [(chunk.kanun_no, chunk.sira) for chunk in found] == [(LAW_A, n) for n in range(3)]


def test_names_a_chunk_as_the_vector_search_does(conn: Connection) -> None:
    chunks = chunks_of(LAW_A)
    source = LawSource(LAW_A, "Örnek Kütüphane Kanunu", date(2000, 1, 1), date(2026, 12, 2), HASH)
    PostgresChunkStore(conn).replace_law(source, chunks, HASH, 1500)
    PostgresArticleEmbeddingStore(conn).write_embeddings(LAW_A, embedded(chunks), make_state())

    [by_text] = PostgresTextSearch(conn).matching("gama", 1)
    [by_vector] = PgVectorSearch(conn, ChunkIndex.ARTICLE).nearest(one_hot(2), 1)

    assert (by_text.kanun_no, by_text.sira, by_text.articles) == (
        by_vector.kanun_no,
        by_vector.sira,
        by_vector.articles,
    )


def test_a_failed_search_does_not_leak_server_text(harness: PostgresTextHarness) -> None:
    harness.add_law(LAW_A, [("1", "kitap")])

    with pytest.raises(StorageError) as caught:
        harness.matching("kitap", -1)

    # PostgreSQL's own text is "LIMIT must not be negative" (sqlstate 2201W).
    assert "sqlstate 2201W" in str(caught.value)
    assert "negative" not in str(caught.value)


def test_searching_on_a_closed_connection_fails_with_storage_error(
    test_database_url: SecretUrl,
) -> None:
    connection = connect(test_database_url.reveal())
    connection.close()

    with pytest.raises(StorageError):
        PostgresTextSearch(connection).matching("kitap", 1)
