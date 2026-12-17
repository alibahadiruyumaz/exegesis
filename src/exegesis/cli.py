"""Command line entry point (composition root, ADR-0006).

``exegesis ingest`` reads the source manifest, connects to PostgreSQL using the
``EXEGESIS_DATABASE_URL`` environment variable, applies the schema and ingests
every law. With ``--embed-articles`` it also embeds the article chunks, and with
``--chunking fixed`` it also writes fixed-size chunks and their embeddings (local
bge-m3, ADR-0002).

``exegesis eval --config {fixed,article,hybrid}`` measures retrieval on the dev
questions of the gold set, through a read-only connection, and writes a JSON and
a Markdown report: ``fixed`` and ``article`` are vector search over the
fixed-size or the article chunks, ``hybrid`` fuses vector and full-text search of
the article chunks.

Only this module builds the concrete stores, the searches and the embedder and
hands them to the inner layers.

Output goes through ``logging`` to stderr. Exit codes:
0 success; 1 manifest, text or parse error (``eval``: gold set, nothing to
measure or report not written); 2 usage error or missing
``EXEGESIS_DATABASE_URL``; 3 database error; 4 embedding error; 5 the index
cannot be searched (``eval``). An error that none of these catches is logged by
``exegesis.uncaught`` (exception types and masked frames, no message) and the process
exits with the interpreter's status 1, the same as exit code 1 above.
"""

import argparse
import logging
import os
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from exegesis.evaluation.gold_set import GoldItem, GoldSetError, Split, load_gold_set
from exegesis.evaluation.report import ReportError, build_report, file_sha256, write_report
from exegesis.evaluation.retrieval_eval import EvalError, RetrievalReport, run_retrieval_eval
from exegesis.infrastructure.git_state import read_git_state
from exegesis.infrastructure.postgres import (
    ChunkIndex,
    PgVectorSearch,
    PostgresArticleEmbeddingStore,
    PostgresChunkStore,
    PostgresFixedChunkStore,
    PostgresTextSearch,
    apply_schema,
    connect,
)
from exegesis.ingestion.parser import ParseError
from exegesis.ingestion.ports import Embedder, EmbeddingError, StorageError
from exegesis.ingestion.service import (
    FixedIngestResult,
    IngestResult,
    ingest_article_embeddings,
    ingest_fixed_law,
    ingest_law,
)
from exegesis.ingestion.source import SourceError, load_manifest
from exegesis.retrieval.hybrid import CANDIDATE_DEPTH, RRF_K, HybridRetriever
from exegesis.retrieval.ports import ChunkSearch, RetrievalError, Retriever, TextSearch
from exegesis.retrieval.vector import VectorRetriever
from exegesis.uncaught import install_excepthook

logger = logging.getLogger(__name__)

DATABASE_URL_VARIABLE = "EXEGESIS_DATABASE_URL"

CHUNKING_ARTICLE = "article"
CHUNKING_FIXED = "fixed"
CONFIG_HYBRID = "hybrid"

EXIT_OK = 0
EXIT_DATA_ERROR = 1
EXIT_USAGE_ERROR = 2
EXIT_STORAGE_ERROR = 3
EXIT_EMBEDDING_ERROR = 4
EXIT_RETRIEVAL_ERROR = 5

EVAL_K = 5
# --config value -> the index searched and the retriever name in the report.
EVAL_CONFIGS = {
    CHUNKING_FIXED: (ChunkIndex.FIXED, "vector/chunks_fixed"),
    CHUNKING_ARTICLE: (ChunkIndex.ARTICLE, "vector/chunks"),
    CONFIG_HYBRID: (
        ChunkIndex.ARTICLE,
        f"hybrid/chunks(rrf_k={RRF_K},depth={CANDIDATE_DEPTH})",
    ),
}


def main(
    argv: Sequence[str] | None = None,
    embedder: Embedder | None = None,
    search: ChunkSearch | None = None,
    text_search: TextSearch | None = None,
) -> int:
    """Run the command named in ``argv`` and return the process exit code.

    ``embedder`` replaces the local bge-m3 model; ``ingest --embed-articles``,
    ``ingest --chunking fixed`` and ``eval`` use it.
    ``search`` replaces the PostgreSQL vector search of ``eval``, which then needs
    no database; ``hybrid`` then needs ``text_search`` as well.
    """
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    install_excepthook()
    args = _parser().parse_args(argv)
    if args.command == "eval":
        return _eval_command(args, embedder, search, text_search)
    return _ingest_command(args, embedder)


def _ingest_command(args: argparse.Namespace, embedder: Embedder | None) -> int:
    url = os.environ.get(DATABASE_URL_VARIABLE, "")
    if not url:
        logger.error("error: %s is not set", DATABASE_URL_VARIABLE)
        return EXIT_USAGE_ERROR

    try:
        results, fixed_results = _ingest(
            url, args.manifest, args.raw_dir, args.chunking, args.embed_articles, embedder
        )
    except (SourceError, ParseError) as error:
        logger.error("error: %s", error)
        return EXIT_DATA_ERROR
    except StorageError as error:
        logger.error("error: %s", error)
        return EXIT_STORAGE_ERROR
    except EmbeddingError as error:
        logger.error("error: %s", error)
        return EXIT_EMBEDDING_ERROR

    logger.info(
        "total laws=%d articles=%d chunks=%d",
        len(results),
        sum(result.articles for result in results),
        sum(result.chunks for result in results),
    )
    if args.chunking == CHUNKING_FIXED:
        logger.info("total fixed_chunks=%d", sum(result.chunks for result in fixed_results))
    return EXIT_OK


def _eval_command(
    args: argparse.Namespace,
    embedder: Embedder | None,
    search: ChunkSearch | None,
    text_search: TextSearch | None,
) -> int:
    url = ""
    if search is None:
        url = os.environ.get(DATABASE_URL_VARIABLE, "")
        if not url:
            logger.error("error: %s is not set", DATABASE_URL_VARIABLE)
            return EXIT_USAGE_ERROR
    elif args.config == CONFIG_HYBRID and text_search is None:
        logger.error("error: the hybrid config needs a text search")
        return EXIT_USAGE_ERROR

    try:
        _evaluate(url, args.config, args.gold_set, args.out_dir, embedder, search, text_search)
    except (GoldSetError, OSError, EvalError, ReportError) as error:
        logger.error("error: %s", error)
        return EXIT_DATA_ERROR
    except StorageError as error:
        logger.error("error: %s", error)
        return EXIT_STORAGE_ERROR
    except EmbeddingError as error:
        logger.error("error: %s", error)
        return EXIT_EMBEDDING_ERROR
    except RetrievalError as error:
        logger.error("error: %s", error)
        return EXIT_RETRIEVAL_ERROR
    return EXIT_OK


def _evaluate(
    url: str,
    config: str,
    gold_set: Path,
    out_dir: Path,
    embedder: Embedder | None,
    search: ChunkSearch | None,
    text_search: TextSearch | None,
) -> None:
    """Measure and write the report; the gold set is read before connecting."""
    index, retriever_name = EVAL_CONFIGS[config]
    items = load_gold_set(gold_set)
    gold_set_sha256 = file_sha256(gold_set)
    used_embedder = _local_embedder() if embedder is None else embedder
    if search is None:
        with connect(url, read_only=True) as conn:
            result = _measure(
                items,
                config,
                PgVectorSearch(conn, index),
                PostgresTextSearch(conn),
                used_embedder,
            )
    else:
        result = _measure(items, config, search, text_search, used_embedder)

    state = read_git_state()
    report = build_report(
        result,
        used_embedder,
        config=config,
        retriever=retriever_name,
        gold_set_sha256=gold_set_sha256,
        commit=state.commit,
        dirty=state.dirty,
        created_at=_now(),
    )
    json_path, markdown_path = write_report(report, out_dir)
    logger.info(
        "recall@%d=%.4f mrr@%d=%.4f measured=%d",
        report.k,
        report.recall_at_5,
        report.k,
        report.mrr_at_5,
        report.measured_count,
    )
    logger.info("report: %s", json_path)
    logger.info("report: %s", markdown_path)


def _measure(
    items: list[GoldItem],
    config: str,
    search: ChunkSearch,
    text_search: TextSearch | None,
    embedder: Embedder,
) -> RetrievalReport:
    retriever: Retriever = VectorRetriever(search, embedder)
    if config == CONFIG_HYBRID:
        if text_search is None:
            raise ValueError("the hybrid config needs a text search")
        retriever = HybridRetriever(retriever, text_search)
    return run_retrieval_eval(items, retriever, k=EVAL_K, splits={Split.DEV})


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="exegesis")
    commands = parser.add_subparsers(dest="command", required=True)
    ingest = commands.add_parser(
        "ingest",
        help="load the laws in the manifest into PostgreSQL",
        description=f"Load the laws in the manifest into PostgreSQL ({DATABASE_URL_VARIABLE}).",
    )
    ingest.add_argument(
        "--manifest",
        type=Path,
        default=Path("data/sources.json"),
        help="source manifest, relative to the working directory (default: %(default)s)",
    )
    ingest.add_argument(
        "--raw-dir",
        type=Path,
        default=Path("data/raw"),
        help="folder of <kanun_no>.txt files, relative to the working directory "
        "(default: %(default)s)",
    )
    ingest.add_argument(
        "--chunking",
        choices=[CHUNKING_ARTICLE, CHUNKING_FIXED],
        default=CHUNKING_ARTICLE,
        help="article: article chunks only; fixed: article chunks plus fixed-size chunks "
        "(default: %(default)s)",
    )
    ingest.add_argument(
        "--embed-articles",
        action="store_true",
        help="also embed the article chunks",
    )
    evaluate = commands.add_parser(
        "eval",
        help="measure retrieval on the dev questions of the gold set",
        description="Measure Recall@5 and MRR@5 on the dev questions of the gold set "
        f"({DATABASE_URL_VARIABLE}).",
    )
    evaluate.add_argument(
        "--config",
        choices=list(EVAL_CONFIGS),
        required=True,
        help="fixed: vector search over the fixed-size chunks; article: over the article "
        "chunks; hybrid: vector and full-text search of the article chunks",
    )
    evaluate.add_argument(
        "--gold-set",
        type=Path,
        default=Path("eval/gold_set.jsonl"),
        help="gold set, relative to the working directory (default: %(default)s)",
    )
    evaluate.add_argument(
        "--out-dir",
        type=Path,
        default=Path("eval/reports"),
        help="folder for the reports, relative to the working directory (default: %(default)s)",
    )
    return parser


def _now() -> datetime:
    """The time a report is stamped with; tests replace it."""
    return datetime.now(UTC)


def _local_embedder() -> Embedder:
    # Imported here so that article-only runs never touch the embedding adapter.
    from exegesis.infrastructure.bge_m3 import BgeM3Embedder

    return BgeM3Embedder()  # cheap: the model is loaded by the first embed call


def _ingest(
    url: str,
    manifest: Path,
    raw_dir: Path,
    chunking: str,
    embed_articles: bool,
    embedder: Embedder | None,
) -> tuple[list[IngestResult], list[FixedIngestResult]]:
    """Ingest every law in the manifest; the manifest is read before connecting.

    Each law gets its article chunks first (they write the ``laws`` row the other
    tables refer to), then their embeddings if asked, then with ``fixed`` its fixed
    chunks, in separate transactions. One embedder serves both.
    """
    sources = load_manifest(manifest)
    used_embedder: Embedder | None = None
    if embed_articles or chunking == CHUNKING_FIXED:
        used_embedder = _local_embedder() if embedder is None else embedder
    with connect(url) as conn:
        apply_schema(conn)
        store = PostgresChunkStore(conn)
        embedding_store = PostgresArticleEmbeddingStore(conn)
        fixed_store = PostgresFixedChunkStore(conn)
        results: list[IngestResult] = []
        fixed_results: list[FixedIngestResult] = []
        for source in sources:
            results.append(ingest_law(source, raw_dir, store))
            if used_embedder is None:
                continue
            if embed_articles:
                ingest_article_embeddings(source, raw_dir, embedding_store, used_embedder)
            if chunking == CHUNKING_FIXED:
                fixed_results.append(ingest_fixed_law(source, raw_dir, fixed_store, used_embedder))
        return results, fixed_results
