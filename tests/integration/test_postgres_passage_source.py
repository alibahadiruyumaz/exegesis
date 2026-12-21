"""PostgresPassageSource against a real PostgreSQL test database.

The article table stores no ``sira``: the searches derive it with ``row_number``.
The adapter must number the same way, or it returns another chunk's text.
"""

from collections.abc import Sequence
from datetime import date

import psycopg
import pytest
from article_store_contract import HASH, LAW_A, LAW_B, embedded, make_chunk, make_state, one_hot
from fixed_store_contract import chunks_of as fixed_chunks_of
from fixed_store_contract import embedded as fixed_embedded
from fixed_store_contract import make_state as make_fixed_state
from integration.db_guard import SecretUrl
from integration.law_rows import add_law

from exegesis.generation.models import Passage
from exegesis.infrastructure.postgres import (
    ChunkIndex,
    PgVectorSearch,
    PostgresArticleEmbeddingStore,
    PostgresChunkStore,
    PostgresFixedChunkStore,
    PostgresPassageSource,
    PostgresTextSearch,
    connect,
)
from exegesis.ingestion.models import Chunk, LawSource
from exegesis.ingestion.ports import StorageError
from exegesis.retrieval.ports import RetrievedChunk

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]


def write_law(conn: Connection, kanun_no: int, chunks: Sequence[Chunk]) -> None:
    source = LawSource(
        kanun_no, "Örnek Kütüphane Kanunu", date(2000, 1, 1), date(2026, 12, 2), HASH
    )
    PostgresChunkStore(conn).replace_law(source, chunks, HASH, 1500)


def numbered_chunks(kanun_no: int) -> list[Chunk]:
    """Article numbers whose text order ("10", "11", "9") differs from document order."""
    return [
        make_chunk(kanun_no, madde_no, None, f"kanun {kanun_no} madde {madde_no}")
        for madde_no in ("9", "10", "11")
    ]


def wanted(kanun_no: int, sira: int) -> RetrievedChunk:
    """A retrieved chunk as the adapter reads it: only law and position matter."""
    return RetrievedChunk(kanun_no, sira, (), 0.0)


def test_returns_one_passage_per_chunk_in_the_given_order(conn: Connection) -> None:
    write_law(conn, LAW_A, numbered_chunks(LAW_A))
    write_law(conn, LAW_B, numbered_chunks(LAW_B))
    source = PostgresPassageSource(conn, ChunkIndex.ARTICLE)

    passages = source.passages([wanted(LAW_B, 0), wanted(LAW_A, 2), wanted(LAW_A, 0)])

    assert passages == [
        Passage(LAW_B, ((LAW_B, "9"),), f"kanun {LAW_B} madde 9"),
        Passage(LAW_A, ((LAW_A, "11"),), f"kanun {LAW_A} madde 11"),
        Passage(LAW_A, ((LAW_A, "9"),), f"kanun {LAW_A} madde 9"),
    ]


def test_passage_matches_the_chunk_the_vector_search_returned(conn: Connection) -> None:
    for first, kanun_no in ((0, LAW_A), (3, LAW_B)):
        chunks = numbered_chunks(kanun_no)
        write_law(conn, kanun_no, chunks)
        PostgresArticleEmbeddingStore(conn).write_embeddings(
            kanun_no, embedded(chunks, first), make_state()
        )
    search = PgVectorSearch(conn, ChunkIndex.ARTICLE)
    source = PostgresPassageSource(conn, ChunkIndex.ARTICLE)
    expected = numbered_chunks(LAW_A) + numbered_chunks(LAW_B)

    for position, chunk in enumerate(expected):
        [found] = search.nearest(one_hot(position), 1)
        [passage] = source.passages([found])

        assert (passage.text, passage.articles) == (chunk.metin, found.articles)


def test_passage_matches_the_chunk_the_text_search_returned(conn: Connection) -> None:
    # One word per chunk, so each question finds exactly one chunk. The article numbers
    # ("9", "10", "11") sort differently as text than in document order, so a numbering
    # other than the searches' would read another chunk.
    words = {
        (LAW_A, "9"): "zebra",
        (LAW_A, "10"): "kuantum",
        (LAW_A, "11"): "fotosentez",
        (LAW_B, "9"): "masa",
        (LAW_B, "10"): "bardak",
        (LAW_B, "11"): "pencere",
    }
    for kanun_no in (LAW_A, LAW_B):
        write_law(
            conn,
            kanun_no,
            [
                make_chunk(kanun_no, madde_no, None, f"madde {madde_no} {word} hakkindadir")
                for (law, madde_no), word in words.items()
                if law == kanun_no
            ],
        )
    search = PostgresTextSearch(conn)
    source = PostgresPassageSource(conn, ChunkIndex.ARTICLE)

    for (kanun_no, madde_no), word in words.items():
        [found] = search.matching(word, 1)
        [passage] = source.passages([found])

        assert found.articles == ((kanun_no, madde_no),)
        assert passage == Passage(
            kanun_no, ((kanun_no, madde_no),), f"madde {madde_no} {word} hakkindadir"
        )


def test_numbering_follows_id_after_a_law_is_rewritten(conn: Connection) -> None:
    write_law(conn, LAW_A, numbered_chunks(LAW_A))
    write_law(conn, LAW_B, numbered_chunks(LAW_B))
    write_law(conn, LAW_A, [make_chunk(LAW_A, "2", None, "yeni metin")])
    source = PostgresPassageSource(conn, ChunkIndex.ARTICLE)

    passages = source.passages([wanted(LAW_A, 0)])

    assert passages == [Passage(LAW_A, ((LAW_A, "2"),), "yeni metin")]


@pytest.mark.parametrize("index", list(ChunkIndex), ids=lambda index: index.value)
def test_raises_lookup_error_for_an_unknown_chunk(conn: Connection, index: ChunkIndex) -> None:
    write_law(conn, LAW_A, numbered_chunks(LAW_A))
    source = PostgresPassageSource(conn, index)

    with pytest.raises(LookupError):
        source.passages([wanted(LAW_A, 99)])


def test_reads_fixed_chunks_with_their_articles(conn: Connection) -> None:
    add_law(conn, LAW_A)
    chunks = fixed_chunks_of(LAW_A)
    PostgresFixedChunkStore(conn).replace_fixed_chunks(
        LAW_A, fixed_embedded(chunks), make_fixed_state()
    )
    source = PostgresPassageSource(conn, ChunkIndex.FIXED)

    passages = source.passages([wanted(LAW_A, chunk.sira) for chunk in chunks])

    assert passages == [Passage(LAW_A, chunk.articles, chunk.metin) for chunk in chunks]
    assert any(len(passage.articles) > 1 for passage in passages)


def test_a_failed_read_raises_storage_error(test_database_url: SecretUrl) -> None:
    connection = connect(test_database_url.reveal())
    connection.close()

    with pytest.raises(StorageError):
        PostgresPassageSource(connection, ChunkIndex.ARTICLE).passages([wanted(LAW_A, 0)])
