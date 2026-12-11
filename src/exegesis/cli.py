"""Command line entry point (composition root, ADR-0006).

``exegesis ingest`` reads the source manifest, connects to PostgreSQL using the
``EXEGESIS_DATABASE_URL`` environment variable, applies the schema and ingests
every law. With ``--chunking fixed`` it also writes fixed-size chunks and their
embeddings (local bge-m3, ADR-0002). Only this module builds the concrete stores
and the embedder and hands them to the ingestion layer.

Output goes through ``logging`` to stderr. Exit codes:
0 success; 1 manifest, text or parse error; 2 usage error or missing
``EXEGESIS_DATABASE_URL``; 3 database error; 4 embedding error.
"""

import argparse
import logging
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from exegesis.infrastructure.postgres import (
    PostgresChunkStore,
    PostgresFixedChunkStore,
    apply_schema,
    connect,
)
from exegesis.ingestion.parser import ParseError
from exegesis.ingestion.ports import Embedder, EmbeddingError, StorageError
from exegesis.ingestion.service import (
    FixedIngestResult,
    IngestResult,
    ingest_fixed_law,
    ingest_law,
)
from exegesis.ingestion.source import SourceError, load_manifest

logger = logging.getLogger(__name__)

DATABASE_URL_VARIABLE = "EXEGESIS_DATABASE_URL"

CHUNKING_ARTICLE = "article"
CHUNKING_FIXED = "fixed"

EXIT_OK = 0
EXIT_DATA_ERROR = 1
EXIT_USAGE_ERROR = 2
EXIT_STORAGE_ERROR = 3
EXIT_EMBEDDING_ERROR = 4


def main(argv: Sequence[str] | None = None, embedder: Embedder | None = None) -> int:
    """Run the command named in ``argv`` and return the process exit code.

    ``embedder`` replaces the local bge-m3 model; only ``--chunking fixed`` uses it.
    """
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    args = _parser().parse_args(argv)

    url = os.environ.get(DATABASE_URL_VARIABLE, "")
    if not url:
        logger.error("error: %s is not set", DATABASE_URL_VARIABLE)
        return EXIT_USAGE_ERROR

    try:
        results, fixed_results = _ingest(url, args.manifest, args.raw_dir, args.chunking, embedder)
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
    return parser


def _local_embedder() -> Embedder:
    # Imported here so that article-only runs never touch the embedding adapter.
    from exegesis.infrastructure.bge_m3 import BgeM3Embedder

    return BgeM3Embedder()  # cheap: the model is loaded by the first embed call


def _ingest(
    url: str, manifest: Path, raw_dir: Path, chunking: str, embedder: Embedder | None
) -> tuple[list[IngestResult], list[FixedIngestResult]]:
    """Ingest every law in the manifest; the manifest is read before connecting.

    With ``fixed`` each law gets its article chunks first (they write the ``laws``
    row the fixed chunks refer to), then its fixed chunks, in separate transactions.
    """
    sources = load_manifest(manifest)
    fixed_embedder: Embedder | None = None
    if chunking == CHUNKING_FIXED:
        fixed_embedder = _local_embedder() if embedder is None else embedder
    with connect(url) as conn:
        apply_schema(conn)
        store = PostgresChunkStore(conn)
        fixed_store = PostgresFixedChunkStore(conn)
        results: list[IngestResult] = []
        fixed_results: list[FixedIngestResult] = []
        for source in sources:
            results.append(ingest_law(source, raw_dir, store))
            if fixed_embedder is not None:
                fixed_results.append(ingest_fixed_law(source, raw_dir, fixed_store, fixed_embedder))
        return results, fixed_results
