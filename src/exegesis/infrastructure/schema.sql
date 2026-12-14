-- Exegesis schema (ADR-0006). Idempotent: safe to apply on every run.

CREATE EXTENSION IF NOT EXISTS vector;

-- One row per law. ingest compares text_sha256 and chunk_set_hash to decide
-- whether the chunks must be rewritten.
CREATE TABLE IF NOT EXISTS laws (
    kanun_no            integer     PRIMARY KEY,
    kanun_adi           text        NOT NULL,
    resmi_gazete_tarihi date        NOT NULL,  -- first publication
    kaynak_tarihi       date        NOT NULL,  -- download date of the consolidated text
    text_sha256         char(64)    NOT NULL,
    chunk_set_hash      char(64)    NOT NULL,
    chunk_char_limit    integer     NOT NULL,
    ingested_at         timestamptz NOT NULL DEFAULT now()
);

-- Article-based chunks. fikra_no is NULL when the chunk is the whole article.
-- embedding stays NULL until ingest --embed-articles embeds the chunks.
CREATE TABLE IF NOT EXISTS chunks (
    id         bigint   GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kanun_no   integer  NOT NULL REFERENCES laws (kanun_no) ON DELETE CASCADE,
    madde_no   text     NOT NULL,
    fikra_no   integer,
    bolum      text,
    metin      text     NOT NULL,
    metin_hash char(64) NOT NULL,
    embedding  vector(1024),
    CONSTRAINT chunks_key UNIQUE NULLS NOT DISTINCT (kanun_no, madde_no, fikra_no)
);

-- Fixed-size chunks (baseline A, ADR-0006 appendix). A chunk can cover several
-- articles; madde_nolar lists them in document order and is empty when the chunk
-- touches no article. baslangic and bitis are half-open character offsets.
-- embedding stays NULL until the fixed path embeds its chunks.
CREATE TABLE IF NOT EXISTS chunks_fixed (
    id          bigint   GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kanun_no    integer  NOT NULL REFERENCES laws (kanun_no) ON DELETE CASCADE,
    sira        integer  NOT NULL,
    baslangic   integer  NOT NULL,
    bitis       integer  NOT NULL,
    metin       text     NOT NULL,
    metin_hash  char(64) NOT NULL,
    madde_nolar text[]   NOT NULL,
    embedding   vector(1024),
    CONSTRAINT chunks_fixed_key UNIQUE (kanun_no, sira)
);

-- One row per law that has fixed chunks: how they were made and embedded.
-- Model and revision are both set or both NULL.
CREATE TABLE IF NOT EXISTS chunks_fixed_sets (
    kanun_no           integer     PRIMARY KEY REFERENCES laws (kanun_no) ON DELETE CASCADE,
    chunk_set_hash     char(64)    NOT NULL,
    chunk_size         integer     NOT NULL,
    chunk_overlap      integer     NOT NULL,
    embedding_model    text,
    embedding_revision text,
    ingested_at        timestamptz NOT NULL DEFAULT now(),
    CONSTRAINT chunks_fixed_sets_identity
        CHECK ((embedding_model IS NULL) = (embedding_revision IS NULL))
);

-- One row per law whose article chunks were embedded (baseline B): which chunk
-- set was embedded and by which model. The vectors live in chunks.embedding.
CREATE TABLE IF NOT EXISTS chunks_sets (
    kanun_no           integer     PRIMARY KEY REFERENCES laws (kanun_no) ON DELETE CASCADE,
    chunk_set_hash     char(64)    NOT NULL,
    embedding_model    text        NOT NULL,
    embedding_revision text        NOT NULL,
    ingested_at        timestamptz NOT NULL DEFAULT now()
);
