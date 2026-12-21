"""Vector search against a real PostgreSQL test database.

Shared expectations (tests/search_contract.py) run against ``PgVectorSearch`` on
both indexes: fixed-size chunks and article chunks. The harnesses seed chunks with
SQL, because the stores cannot write a law without an identity or a chunk without
an embedding.
"""

from collections.abc import Sequence
from datetime import date

import psycopg
import pytest
from article_store_contract import chunks_of as article_chunks_of
from article_store_contract import embedded as article_embedded
from article_store_contract import make_state as make_article_state
from fixed_store_contract import HASH, chunks_of, embedded, make_state, one_hot
from integration.db_guard import SecretUrl
from integration.law_rows import add_law as add_law_row
from search_contract import (
    IDENTITY,
    LAW_A,
    SAME,
    SeedChunk,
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

from exegesis.infrastructure.postgres import (
    ChunkIndex,
    PgVectorSearch,
    PostgresArticleEmbeddingStore,
    PostgresChunkStore,
    PostgresFixedChunkStore,
    connect,
)
from exegesis.ingestion.models import LawSource
from exegesis.ingestion.ports import EmbeddingIdentity, StorageError

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

_INSERT_SET = """
INSERT INTO chunks_fixed_sets (kanun_no, chunk_set_hash, chunk_size, chunk_overlap,
                               embedding_model, embedding_revision)
VALUES (%s, %s, %s, %s, %s, %s)
"""
_INSERT_CHUNK = """
INSERT INTO chunks_fixed (kanun_no, sira, baslangic, bitis, metin, metin_hash, madde_nolar,
                          embedding)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s::vector)
"""


_INSERT_ARTICLE_SET = """
INSERT INTO chunks_sets (kanun_no, chunk_set_hash, embedding_model, embedding_revision)
VALUES (%s, %s, %s, %s)
"""
_INSERT_ARTICLE_CHUNK = """
INSERT INTO chunks (kanun_no, madde_no, fikra_no, metin, metin_hash, embedding)
VALUES (%s, %s, %s, %s, %s, %s::vector)
"""


def literal(vector: tuple[float, ...] | None) -> str | None:
    return None if vector is None else "[" + ",".join(map(repr, vector)) + "]"


class PostgresSearchHarness(PgVectorSearch):
    """The search under test plus the seeding the port does not offer."""

    def __init__(self, conn: Connection) -> None:
        super().__init__(conn)
        self._seed_conn = conn

    def add_law(
        self, kanun_no: int, chunks: Sequence[SeedChunk], identity: EmbeddingIdentity | None
    ) -> None:
        model = None if identity is None else identity.model
        revision = None if identity is None else identity.revision
        with self._seed_conn.transaction(), self._seed_conn.cursor() as cur:
            add_law_row(self._seed_conn, kanun_no)
            cur.execute(_INSERT_SET, (kanun_no, HASH, 1000, 200, model, revision))
            cur.executemany(
                _INSERT_CHUNK,
                [
                    (
                        kanun_no,
                        sira,
                        sira * 10,
                        sira * 10 + 10,
                        f"parça {sira}",
                        HASH,
                        list(chunk.madde_nolar),
                        literal(chunk.embedding),
                    )
                    for sira, chunk in enumerate(chunks)
                ],
            )


class ArticleSearchHarness(PgVectorSearch):
    """The article index plus its seeding: one chunk row per ``SeedChunk``, in order.

    A law seeded without an identity gets no ``chunks_sets`` row. ``fikra_no``
    only keeps the rows apart when several chunks name the same article.
    """

    def __init__(self, conn: Connection) -> None:
        super().__init__(conn, ChunkIndex.ARTICLE)
        self._seed_conn = conn

    def add_law(
        self, kanun_no: int, chunks: Sequence[SeedChunk], identity: EmbeddingIdentity | None
    ) -> None:
        with self._seed_conn.transaction(), self._seed_conn.cursor() as cur:
            add_law_row(self._seed_conn, kanun_no)
            if identity is not None:
                cur.execute(
                    _INSERT_ARTICLE_SET, (kanun_no, HASH, identity.model, identity.revision)
                )
            for sira, chunk in enumerate(chunks):
                [madde_no] = chunk.madde_nolar
                cur.execute(
                    _INSERT_ARTICLE_CHUNK,
                    (kanun_no, madde_no, sira + 1, f"parça {sira}", HASH, literal(chunk.embedding)),
                )


@pytest.fixture(params=[PostgresSearchHarness, ArticleSearchHarness], ids=["fixed", "article"])
def harness(
    request: pytest.FixtureRequest, conn: Connection
) -> PostgresSearchHarness | ArticleSearchHarness:
    harness_type: type[PostgresSearchHarness | ArticleSearchHarness] = request.param
    return harness_type(conn)


@pytest.fixture
def fixed_harness(conn: Connection) -> PostgresSearchHarness:
    return PostgresSearchHarness(conn)


@pytest.fixture
def article_harness(conn: Connection) -> ArticleSearchHarness:
    return ArticleSearchHarness(conn)


def test_returns_the_most_similar_first_with_its_score(
    harness: PostgresSearchHarness | ArticleSearchHarness,
) -> None:
    check_returns_the_most_similar_first_with_its_score(harness)


def test_orders_ties_by_law_then_position(
    harness: PostgresSearchHarness | ArticleSearchHarness,
) -> None:
    check_orders_ties_by_law_then_position(harness)


def test_returns_only_the_k_nearest_chunks_when_more_are_stored(
    harness: PostgresSearchHarness | ArticleSearchHarness,
) -> None:
    check_returns_at_most_k(harness)


def test_leaves_out_chunks_without_an_embedding(
    harness: PostgresSearchHarness | ArticleSearchHarness,
) -> None:
    check_leaves_out_chunks_without_an_embedding(harness)


def test_pairs_one_article_with_the_law(
    harness: PostgresSearchHarness | ArticleSearchHarness,
) -> None:
    check_pairs_one_article_with_the_law(harness)


def test_pairs_articles_with_the_law(fixed_harness: PostgresSearchHarness) -> None:
    check_pairs_articles_with_the_law(fixed_harness)


def test_reports_the_identity_of_every_law_with_chunks(
    harness: PostgresSearchHarness | ArticleSearchHarness,
) -> None:
    check_reports_the_identity_of_every_law_with_chunks(harness)


def test_ignores_the_identity_of_a_law_without_chunks(
    harness: PostgresSearchHarness | ArticleSearchHarness,
) -> None:
    check_ignores_the_identity_of_a_law_without_chunks(harness)


def test_nothing_indexed_gives_nothing(
    harness: PostgresSearchHarness | ArticleSearchHarness,
) -> None:
    check_nothing_indexed_gives_nothing(harness)


def test_finds_what_the_fixed_chunk_store_wrote(conn: Connection) -> None:
    add_law_row(conn, LAW_A)
    chunks = chunks_of(LAW_A)
    state = make_state(model=IDENTITY.model, revision=IDENTITY.revision)
    PostgresFixedChunkStore(conn).replace_fixed_chunks(LAW_A, embedded(chunks), state)
    search = PgVectorSearch(conn)

    [found] = search.nearest(one_hot(1), 1)

    assert search.stored_identities() == {IDENTITY}
    assert (found.sira, found.articles) == (chunks[1].sira, chunks[1].articles)


def test_finds_what_the_article_stores_wrote(conn: Connection) -> None:
    chunks = article_chunks_of(LAW_A)
    source = LawSource(LAW_A, "Örnek Kütüphane Kanunu", date(2000, 1, 1), date(2026, 12, 2), HASH)
    PostgresChunkStore(conn).replace_law(source, chunks, HASH, 1500)
    state = make_article_state()
    PostgresArticleEmbeddingStore(conn).write_embeddings(LAW_A, article_embedded(chunks), state)
    search = PgVectorSearch(conn, ChunkIndex.ARTICLE)

    [found] = search.nearest(one_hot(2), 1)

    assert search.stored_identities() == {
        EmbeddingIdentity(state.embedding_model, state.embedding_revision)
    }
    assert (found.sira, found.articles) == (2, ((LAW_A, "2"),))


def test_a_law_with_an_unembedded_article_chunk_has_no_identity(
    article_harness: ArticleSearchHarness,
) -> None:
    article_harness.add_law(LAW_A, [SAME, SeedChunk(("2",), None)], IDENTITY)

    assert article_harness.stored_identities() == {None}


def test_a_failed_search_does_not_leak_server_text(
    harness: PostgresSearchHarness | ArticleSearchHarness,
) -> None:
    harness.add_law(LAW_A, [SAME], IDENTITY)

    with pytest.raises(StorageError) as caught:
        harness.nearest((1.0,), 1)  # one component against vector(1024)

    # pgvector's own text is "different vector dimensions 1024 and 1" (sqlstate 22000).
    assert "sqlstate 22000" in str(caught.value)
    assert "dimensions" not in str(caught.value)


def test_reading_identities_fails_with_storage_error(test_database_url: SecretUrl) -> None:
    connection = connect(test_database_url.reveal())
    connection.close()

    with pytest.raises(StorageError):
        PgVectorSearch(connection).stored_identities()
