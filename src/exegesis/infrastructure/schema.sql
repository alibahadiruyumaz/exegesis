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
-- embedding stays NULL until embeddings are added (Day 7).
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
