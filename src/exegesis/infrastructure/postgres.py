"""PostgreSQL adapters: the ingestion stores and the retrieval searches.

Every statement is a constant SQL string; values are always passed separately
as parameters (``%s``), never formatted into the SQL text (acceptance 33).

Driver errors leave this module only as ``StorageError``. Its message holds fixed
text, the driver's error class name and, if there is one, the SQLSTATE code;
never the server's or libpq's error text, which can quote values or the
connection string. Errors are converted outside each transaction block, so the
transaction has already been rolled back when the conversion happens.
"""

from collections.abc import Sequence
from enum import Enum
from importlib.resources import files
from typing import cast

import psycopg

from exegesis.generation.models import Passage
from exegesis.ingestion.models import Chunk, LawSource
from exegesis.ingestion.ports import (
    EmbeddedArticleChunk,
    EmbeddedChunk,
    EmbeddingIdentity,
    StorageError,
    StoredEmbeddingState,
    StoredFixedState,
    StoredHashes,
)
from exegesis.retrieval.ports import RetrievedChunk

_READ_ONLY_OPTIONS = "-c default_transaction_read_only=on"
# For a connection that serves one question while a client waits (ADR-0007).
_QUESTION_OPTIONS = f"{_READ_ONLY_OPTIONS} -c statement_timeout=5s"
_QUESTION_CONNECT_SECONDS = 5

_SELECT_HASHES = "SELECT text_sha256, chunk_set_hash FROM laws WHERE kanun_no = %s"

_UPSERT_LAW = """
INSERT INTO laws (kanun_no, kanun_adi, resmi_gazete_tarihi, kaynak_tarihi,
                  text_sha256, chunk_set_hash, chunk_char_limit, ingested_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, now())
ON CONFLICT (kanun_no) DO UPDATE SET
    kanun_adi = EXCLUDED.kanun_adi,
    resmi_gazete_tarihi = EXCLUDED.resmi_gazete_tarihi,
    kaynak_tarihi = EXCLUDED.kaynak_tarihi,
    text_sha256 = EXCLUDED.text_sha256,
    chunk_set_hash = EXCLUDED.chunk_set_hash,
    chunk_char_limit = EXCLUDED.chunk_char_limit,
    ingested_at = now()
"""

_DELETE_CHUNKS = "DELETE FROM chunks WHERE kanun_no = %s"

_INSERT_CHUNK = """
INSERT INTO chunks (kanun_no, madde_no, fikra_no, bolum, metin, metin_hash)
VALUES (%s, %s, %s, %s, %s, %s)
"""

_UPDATE_METADATA = """
UPDATE laws
SET kanun_adi = %s, resmi_gazete_tarihi = %s, kaynak_tarihi = %s, chunk_char_limit = %s,
    ingested_at = now()
WHERE kanun_no = %s
  AND (kanun_adi, resmi_gazete_tarihi, kaynak_tarihi, chunk_char_limit)
      IS DISTINCT FROM (%s, %s, %s, %s)
"""


def _failure(error: psycopg.Error) -> str:
    """Describe a driver error by class name and SQLSTATE only, never its text."""
    name = type(error).__name__
    return f"{name}, sqlstate {error.sqlstate}" if error.sqlstate else name


def connect(url: str, *, read_only: bool = False) -> psycopg.Connection[tuple[object, ...]]:
    """Open an autocommit connection; writes group statements in explicit transactions.

    With ``read_only`` every transaction of the session starts read-only. The
    setting is a startup option, not psycopg's ``conn.read_only``: on an
    autocommit connection that attribute only affects ``transaction()`` blocks
    (psycopg 3 documentation). It replaces any ``options`` in the URL or
    ``PGOPTIONS``. It guards against bugs; it is not a security boundary, since
    the session can switch it off.

    Raises StorageError on failure. libpq error texts can quote the connection
    string, password included, so the original error is suppressed (``from None``).
    """
    try:
        if read_only:
            return psycopg.connect(url, autocommit=True, options=_READ_ONLY_OPTIONS)
        return psycopg.connect(url, autocommit=True)
    except psycopg.Error as error:
        raise StorageError(f"cannot connect to the database ({_failure(error)})") from None


def connect_for_question(url: str) -> psycopg.Connection[tuple[object, ...]]:
    """Open a read-only connection that gives up soon: 5 s to connect, 5 s per statement.

    Raises StorageError on failure, as ``connect`` does and for the same reason.
    """
    try:
        return psycopg.connect(
            url,
            autocommit=True,
            options=_QUESTION_OPTIONS,
            connect_timeout=_QUESTION_CONNECT_SECONDS,
        )
    except psycopg.Error as error:
        raise StorageError(f"cannot connect to the database ({_failure(error)})") from None


def apply_schema(conn: psycopg.Connection[tuple[object, ...]]) -> None:
    """Create the extension and tables if they do not exist yet."""
    schema = files("exegesis.infrastructure").joinpath("schema.sql").read_text(encoding="utf-8")
    try:
        conn.execute(schema)
    except psycopg.Error as error:
        raise StorageError(f"cannot apply the schema ({_failure(error)})") from None


class PostgresChunkStore:
    """Stores laws and chunks in PostgreSQL; implements ``ingestion.ports.ChunkStore``."""

    def __init__(self, conn: psycopg.Connection[tuple[object, ...]]) -> None:
        self._conn = conn

    def stored_hashes(self, kanun_no: int) -> StoredHashes | None:
        try:
            row = self._conn.execute(_SELECT_HASHES, (kanun_no,)).fetchone()
        except psycopg.Error as error:
            raise StorageError(f"cannot read law {kanun_no} ({_failure(error)})") from None
        if row is None:
            return None
        return StoredHashes(text_sha256=str(row[0]), chunk_set_hash=str(row[1]))

    def replace_law(
        self,
        source: LawSource,
        chunks: Sequence[Chunk],
        chunk_set_hash: str,
        chunk_char_limit: int,
    ) -> None:
        try:
            with self._conn.transaction(), self._conn.cursor() as cur:
                cur.execute(
                    _UPSERT_LAW,
                    (
                        source.kanun_no,
                        source.kanun_adi,
                        source.resmi_gazete_tarihi,
                        source.kaynak_tarihi,
                        source.text_sha256,
                        chunk_set_hash,
                        chunk_char_limit,
                    ),
                )
                cur.execute(_DELETE_CHUNKS, (source.kanun_no,))
                cur.executemany(
                    _INSERT_CHUNK,
                    [
                        (c.kanun_no, c.madde_no, c.fikra_no, c.bolum, c.metin, c.metin_hash)
                        for c in chunks
                    ],
                )
        except psycopg.Error as error:
            # The transaction block has already rolled back when this runs.
            raise StorageError(f"cannot write law {source.kanun_no} ({_failure(error)})") from None

    def update_law_metadata(self, source: LawSource, chunk_char_limit: int) -> bool:
        values = (
            source.kanun_adi,
            source.resmi_gazete_tarihi,
            source.kaynak_tarihi,
            chunk_char_limit,
        )
        try:
            with self._conn.transaction():
                cur = self._conn.execute(_UPDATE_METADATA, (*values, source.kanun_no, *values))
        except psycopg.Error as error:
            raise StorageError(f"cannot update law {source.kanun_no} ({_failure(error)})") from None
        return cur.rowcount == 1


_SELECT_FIXED_STATE = """
SELECT chunk_set_hash, chunk_size, chunk_overlap, embedding_model, embedding_revision
FROM chunks_fixed_sets WHERE kanun_no = %s
"""

_UPSERT_FIXED_STATE = """
INSERT INTO chunks_fixed_sets (kanun_no, chunk_set_hash, chunk_size, chunk_overlap,
                               embedding_model, embedding_revision, ingested_at)
VALUES (%s, %s, %s, %s, %s, %s, now())
ON CONFLICT (kanun_no) DO UPDATE SET
    chunk_set_hash = EXCLUDED.chunk_set_hash,
    chunk_size = EXCLUDED.chunk_size,
    chunk_overlap = EXCLUDED.chunk_overlap,
    embedding_model = EXCLUDED.embedding_model,
    embedding_revision = EXCLUDED.embedding_revision,
    ingested_at = now()
"""

_DELETE_FIXED_CHUNKS = "DELETE FROM chunks_fixed WHERE kanun_no = %s"

_INSERT_FIXED_CHUNK = """
INSERT INTO chunks_fixed (kanun_no, sira, baslangic, bitis, metin, metin_hash, madde_nolar,
                          embedding)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s::vector)
"""


def _vector_literal(vector: tuple[float, ...]) -> str:
    """pgvector's text form, ``[x,y,...]``; passed as a parameter, never as SQL text."""
    return "[" + ",".join(str(float(value)) for value in vector) + "]"


class PostgresFixedChunkStore:
    """Stores fixed-size chunks in PostgreSQL; implements ``ingestion.ports.FixedChunkStore``."""

    def __init__(self, conn: psycopg.Connection[tuple[object, ...]]) -> None:
        self._conn = conn

    def stored_fixed_state(self, kanun_no: int) -> StoredFixedState | None:
        try:
            row = self._conn.execute(_SELECT_FIXED_STATE, (kanun_no,)).fetchone()
        except psycopg.Error as error:
            raise StorageError(
                f"cannot read fixed chunks of law {kanun_no} ({_failure(error)})"
            ) from None
        if row is None:
            return None
        model, revision = row[3], row[4]
        return StoredFixedState(
            chunk_set_hash=str(row[0]),
            size=int(str(row[1])),
            overlap=int(str(row[2])),
            embedding_model=None if model is None else str(model),
            embedding_revision=None if revision is None else str(revision),
        )

    def replace_fixed_chunks(
        self, kanun_no: int, chunks: Sequence[EmbeddedChunk], state: StoredFixedState
    ) -> None:
        # A half-filled identity is left to the table's CHECK constraint.
        if state.embedding_model is None and state.embedding_revision is None:
            raise StorageError(
                f"cannot write fixed chunks of law {kanun_no} (no embedding identity)"
            )
        try:
            with self._conn.transaction(), self._conn.cursor() as cur:
                cur.execute(
                    _UPSERT_FIXED_STATE,
                    (
                        kanun_no,
                        state.chunk_set_hash,
                        state.size,
                        state.overlap,
                        state.embedding_model,
                        state.embedding_revision,
                    ),
                )
                cur.execute(_DELETE_FIXED_CHUNKS, (kanun_no,))
                cur.executemany(
                    _INSERT_FIXED_CHUNK,
                    [
                        (
                            kanun_no,
                            e.chunk.sira,
                            e.chunk.start,
                            e.chunk.end,
                            e.chunk.metin,
                            e.chunk.metin_hash,
                            [madde_no for _, madde_no in e.chunk.articles],
                            _vector_literal(e.embedding),
                        )
                        for e in chunks
                    ],
                )
        except psycopg.Error as error:
            raise StorageError(
                f"cannot write fixed chunks of law {kanun_no} ({_failure(error)})"
            ) from None


# No row if a chunk of the law has no embedding: its chunks were rewritten since.
_SELECT_EMBEDDING_STATE = """
SELECT chunk_set_hash, embedding_model, embedding_revision
FROM chunks_sets s
WHERE s.kanun_no = %s
  AND NOT EXISTS (SELECT 1 FROM chunks c WHERE c.kanun_no = s.kanun_no AND c.embedding IS NULL)
"""

_COUNT_LAW_CHUNKS = "SELECT count(*) FROM chunks WHERE kanun_no = %s"

# IS NOT DISTINCT FROM: fikra_no is NULL when the chunk is the whole article.
_UPDATE_EMBEDDING = """
UPDATE chunks SET embedding = %s::vector
WHERE kanun_no = %s AND madde_no = %s AND fikra_no IS NOT DISTINCT FROM %s AND metin_hash = %s
"""

_UPSERT_EMBEDDING_STATE = """
INSERT INTO chunks_sets (kanun_no, chunk_set_hash, embedding_model, embedding_revision,
                         ingested_at)
VALUES (%s, %s, %s, %s, now())
ON CONFLICT (kanun_no) DO UPDATE SET
    chunk_set_hash = EXCLUDED.chunk_set_hash,
    embedding_model = EXCLUDED.embedding_model,
    embedding_revision = EXCLUDED.embedding_revision,
    ingested_at = now()
"""


class PostgresArticleEmbeddingStore:
    """Stores article chunk embeddings in PostgreSQL.

    Implements ``ingestion.ports.ArticleEmbeddingStore``.
    """

    def __init__(self, conn: psycopg.Connection[tuple[object, ...]]) -> None:
        self._conn = conn

    def stored_embedding_state(self, kanun_no: int) -> StoredEmbeddingState | None:
        try:
            row = self._conn.execute(_SELECT_EMBEDDING_STATE, (kanun_no,)).fetchone()
        except psycopg.Error as error:
            raise StorageError(
                f"cannot read embeddings of law {kanun_no} ({_failure(error)})"
            ) from None
        if row is None:
            return None
        return StoredEmbeddingState(str(row[0]), str(row[1]), str(row[2]))

    def write_embeddings(
        self,
        kanun_no: int,
        chunks: Sequence[EmbeddedArticleChunk],
        state: StoredEmbeddingState,
    ) -> None:
        keys = {(e.chunk.madde_no, e.chunk.fikra_no) for e in chunks}
        if len(keys) != len(chunks):
            raise StorageError(
                f"cannot write embeddings of law {kanun_no} (a chunk is given twice)"
            )
        try:
            # Raising inside the block rolls the transaction back.
            with self._conn.transaction(), self._conn.cursor() as cur:
                cur.execute(_COUNT_LAW_CHUNKS, (kanun_no,))
                if cur.fetchone() != (len(chunks),):
                    raise StorageError(
                        f"cannot write embeddings of law {kanun_no} (chunk count differs)"
                    )
                for e in chunks:
                    cur.execute(
                        _UPDATE_EMBEDDING,
                        (
                            _vector_literal(e.embedding),
                            kanun_no,
                            e.chunk.madde_no,
                            e.chunk.fikra_no,
                            e.chunk.metin_hash,
                        ),
                    )
                    if cur.rowcount != 1:
                        raise StorageError(
                            f"cannot write embeddings of law {kanun_no} (a chunk is not stored)"
                        )
                cur.execute(
                    _UPSERT_EMBEDDING_STATE,
                    (
                        kanun_no,
                        state.chunk_set_hash,
                        state.embedding_model,
                        state.embedding_revision,
                    ),
                )
        except psycopg.Error as error:
            raise StorageError(
                f"cannot write embeddings of law {kanun_no} ({_failure(error)})"
            ) from None


_SELECT_IDENTITIES = """
SELECT DISTINCT s.embedding_model, s.embedding_revision
FROM chunks_fixed_sets s
WHERE EXISTS (SELECT 1 FROM chunks_fixed c WHERE c.kanun_no = s.kanun_no)
"""

_SELECT_NEAREST = """
SELECT kanun_no, sira, madde_nolar, 1 - (embedding <=> %s::vector) AS score
FROM chunks_fixed
WHERE embedding IS NOT NULL
ORDER BY embedding <=> %s::vector, kanun_no, sira
LIMIT %s
"""


# A law gets no identity if any of its chunks lacks an embedding: it is only
# partly searchable, so the retriever must refuse the index.
_SELECT_ARTICLE_IDENTITIES = """
SELECT DISTINCT s.embedding_model, s.embedding_revision
FROM (SELECT kanun_no, bool_and(embedding IS NOT NULL) AS complete
      FROM chunks GROUP BY kanun_no) c
LEFT JOIN chunks_sets s ON s.kanun_no = c.kanun_no AND c.complete
"""

# sira counts every chunk of the law in insertion (document) order, so it is
# numbered before the unembedded ones are left out.
_SELECT_NEAREST_ARTICLES = """
SELECT kanun_no, sira, ARRAY[madde_no] AS madde_nolar, 1 - (embedding <=> %s::vector) AS score
FROM (SELECT kanun_no, madde_no, embedding,
             row_number() OVER (PARTITION BY kanun_no ORDER BY id) - 1 AS sira
      FROM chunks) numbered
WHERE embedding IS NOT NULL
ORDER BY embedding <=> %s::vector, kanun_no, sira
LIMIT %s
"""


# plainto_tsquery reads the question as plain text and ANDs its terms; "&" is then
# turned into "|" so one shared term is enough (ADR-0002). sira is numbered over
# every chunk of the law, before the match filter, as in the vector search. The
# last argument of ts_rank_cd (1) divides by 1 + log of the chunk's length.
_SELECT_MATCHING_ARTICLES = """
WITH q AS (SELECT replace(plainto_tsquery('turkish', %s)::text, '&', '|')::tsquery AS query)
SELECT kanun_no, sira, ARRAY[madde_no] AS madde_nolar,
       ts_rank_cd(to_tsvector('turkish', metin), q.query, 1) AS score
FROM (SELECT kanun_no, madde_no, metin,
             row_number() OVER (PARTITION BY kanun_no ORDER BY id) - 1 AS sira
      FROM chunks) numbered, q
WHERE to_tsvector('turkish', metin) @@ q.query
ORDER BY score DESC, kanun_no, sira
LIMIT %s
"""


_SELECT_ARTICLE_SET_HASHES = """
SELECT l.kanun_no, l.chunk_set_hash, s.chunk_set_hash
FROM laws l LEFT JOIN chunks_sets s ON s.kanun_no = l.kanun_no
ORDER BY l.kanun_no
"""

_SELECT_FIXED_SET_HASHES = """
SELECT l.kanun_no, s.chunk_set_hash
FROM laws l LEFT JOIN chunks_fixed_sets s ON s.kanun_no = l.kanun_no
ORDER BY l.kanun_no
"""


def read_chunk_sets(
    conn: psycopg.Connection[tuple[object, ...]],
) -> tuple[dict[str, str], dict[str, str]]:
    """The stored article and fixed chunk set hash of every law, by ``kanun_no``.

    Raises ``StorageError`` for a law whose article embeddings are missing or
    belong to other chunks, or that has no fixed chunk set.
    """
    try:
        articles = conn.execute(_SELECT_ARTICLE_SET_HASHES).fetchall()
        fixed = conn.execute(_SELECT_FIXED_SET_HASHES).fetchall()
    except psycopg.Error as error:
        raise StorageError(f"cannot read the chunk set hashes ({_failure(error)})") from None
    for kanun_no, chunk_hash, embedded_hash in articles:
        if chunk_hash != embedded_hash:
            raise StorageError(f"article embeddings of law {kanun_no} are missing or stale")
    for kanun_no, fixed_hash in fixed:
        if fixed_hash is None:
            raise StorageError(f"law {kanun_no} has no fixed chunk set")
    return (
        {str(kanun_no): str(chunk_hash) for kanun_no, chunk_hash, _ in articles},
        {str(kanun_no): str(fixed_hash) for kanun_no, fixed_hash in fixed},
    )


class ChunkIndex(Enum):
    """Which chunk table is searched: fixed-size (baseline A) or article (baseline B)."""

    FIXED = "fixed"
    ARTICLE = "article"


# The index picks a pair of constant statements; no table name is ever formatted in.
_SEARCH_STATEMENTS = {
    ChunkIndex.FIXED: (_SELECT_IDENTITIES, _SELECT_NEAREST),
    ChunkIndex.ARTICLE: (_SELECT_ARTICLE_IDENTITIES, _SELECT_NEAREST_ARTICLES),
}


def _retrieved(row: tuple[object, ...]) -> RetrievedChunk:
    """Build a chunk from a ``(kanun_no, sira, madde_nolar, score)`` row."""
    kanun_no = int(str(row[0]))
    return RetrievedChunk(
        kanun_no=kanun_no,
        sira=int(str(row[1])),
        articles=tuple((kanun_no, str(m)) for m in cast(Sequence[str], row[2])),
        score=float(str(row[3])),
    )


class PgVectorSearch:
    """Searches one chunk index with pgvector; implements ``retrieval.ports.ChunkSearch``."""

    def __init__(
        self, conn: psycopg.Connection[tuple[object, ...]], index: ChunkIndex = ChunkIndex.FIXED
    ) -> None:
        self._conn = conn
        self._index = index
        self._select_identities, self._select_nearest = _SEARCH_STATEMENTS[index]

    def stored_identities(self) -> frozenset[EmbeddingIdentity | None]:
        try:
            rows = self._conn.execute(self._select_identities).fetchall()
        except psycopg.Error as error:
            raise StorageError(f"cannot read the index identities ({_failure(error)})") from None
        # Model and revision are both set or both NULL: a CHECK on the fixed table,
        # NOT NULL columns behind a LEFT JOIN for the article one.
        return frozenset(
            None if model is None else EmbeddingIdentity(str(model), str(revision))
            for model, revision in rows
        )

    def nearest(self, embedding: tuple[float, ...], k: int) -> Sequence[RetrievedChunk]:
        vector = _vector_literal(embedding)
        try:
            rows = self._conn.execute(self._select_nearest, (vector, vector, k)).fetchall()
        except psycopg.Error as error:
            raise StorageError(
                f"cannot search the {self._index.value} chunks ({_failure(error)})"
            ) from None
        return [_retrieved(row) for row in rows]


class PostgresTextSearch:
    """Full-text search of the article chunks; implements ``retrieval.ports.TextSearch``."""

    def __init__(self, conn: psycopg.Connection[tuple[object, ...]]) -> None:
        self._conn = conn

    def matching(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        try:
            rows = self._conn.execute(_SELECT_MATCHING_ARTICLES, (question, k)).fetchall()
        except psycopg.Error as error:
            raise StorageError(f"cannot search the chunk texts ({_failure(error)})") from None
        return [_retrieved(row) for row in rows]


# The article index has no sira column: it is numbered exactly as the searches
# number it (every chunk of the law, ordered by id), so the pair names the same row.
_SELECT_ARTICLE_PASSAGES = """
SELECT kanun_no, sira, ARRAY[madde_no] AS madde_nolar, metin
FROM (SELECT kanun_no, madde_no, metin,
             row_number() OVER (PARTITION BY kanun_no ORDER BY id) - 1 AS sira
      FROM chunks) numbered
WHERE (kanun_no, sira) IN (SELECT * FROM unnest(%s::int[], %s::int[]))
"""

_SELECT_FIXED_PASSAGES = """
SELECT kanun_no, sira, madde_nolar, metin
FROM chunks_fixed
WHERE (kanun_no, sira) IN (SELECT * FROM unnest(%s::int[], %s::int[]))
"""

_PASSAGE_STATEMENTS = {
    ChunkIndex.FIXED: _SELECT_FIXED_PASSAGES,
    ChunkIndex.ARTICLE: _SELECT_ARTICLE_PASSAGES,
}


class PostgresPassageSource:
    """Reads the text of retrieved chunks; implements ``generation.ports.PassageSource``.

    ``index`` must be the one that was searched. Known limit: ``sira`` is a
    position, so a law re-ingested between the search and this read can give
    another chunk's text.
    """

    def __init__(self, conn: psycopg.Connection[tuple[object, ...]], index: ChunkIndex) -> None:
        self._conn = conn
        self._index = index
        self._select = _PASSAGE_STATEMENTS[index]

    def passages(self, chunks: Sequence[RetrievedChunk]) -> list[Passage]:
        keys = [(chunk.kanun_no, chunk.sira) for chunk in chunks]
        try:
            rows = self._conn.execute(
                self._select, ([k for k, _ in keys], [s for _, s in keys])
            ).fetchall()
        except psycopg.Error as error:
            raise StorageError(
                f"cannot read the {self._index.value} passages ({_failure(error)})"
            ) from None
        found = {(int(str(row[0])), int(str(row[1]))): _passage(row) for row in rows}
        # An unknown chunk raises KeyError, which is the LookupError the port asks for.
        return [found[key] for key in keys]


def _passage(row: tuple[object, ...]) -> Passage:
    """Build a passage from a ``(kanun_no, sira, madde_nolar, metin)`` row."""
    kanun_no = int(str(row[0]))
    return Passage(
        kanun_no=kanun_no,
        articles=tuple((kanun_no, str(m)) for m in cast(Sequence[str], row[2])),
        text=str(row[3]),
    )
