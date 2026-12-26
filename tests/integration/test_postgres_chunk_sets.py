"""The chunk set hashes that ``eval/frozen.json`` records, read from PostgreSQL."""

import psycopg
import pytest
from fixed_store_contract import HASH
from integration.law_rows import add_law

from exegesis.infrastructure.postgres import read_chunk_sets
from exegesis.ingestion.ports import StorageError

pytestmark = pytest.mark.integration

Connection = psycopg.Connection[tuple[object, ...]]

LAW = 9001
FIXED = "f" * 64


def add_embedded_set(conn: Connection, chunk_set_hash: str = HASH) -> None:
    conn.execute(
        "INSERT INTO chunks_sets (kanun_no, chunk_set_hash, embedding_model, "
        "embedding_revision, ingested_at) VALUES (%s, %s, 'm', '1', now())",
        (LAW, chunk_set_hash),
    )


def add_fixed_set(conn: Connection) -> None:
    conn.execute(
        "INSERT INTO chunks_fixed_sets (kanun_no, chunk_set_hash, chunk_size, chunk_overlap, "
        "embedding_model, embedding_revision, ingested_at) "
        "VALUES (%s, %s, 800, 100, 'm', '1', now())",
        (LAW, FIXED),
    )


def test_gives_the_article_and_fixed_set_hashes_by_law(conn: Connection) -> None:
    add_law(conn, LAW)
    add_embedded_set(conn)
    add_fixed_set(conn)

    assert read_chunk_sets(conn) == ({"9001": HASH}, {"9001": FIXED})


@pytest.mark.parametrize("state", ["no-embeddings", "stale-embeddings", "no-fixed-set"])
def test_refuses_a_law_whose_sets_are_missing_or_stale(conn: Connection, state: str) -> None:
    add_law(conn, LAW)
    if state != "no-embeddings":
        add_embedded_set(conn, "0" * 64 if state == "stale-embeddings" else HASH)
    if state != "no-fixed-set":
        add_fixed_set(conn)

    with pytest.raises(StorageError, match="9001"):
        read_chunk_sets(conn)
