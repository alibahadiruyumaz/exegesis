"""Command line entry point (composition root, ADR-0006).

``exegesis ingest`` reads the source manifest, connects to PostgreSQL using the
``EXEGESIS_DATABASE_URL`` environment variable, applies the schema and ingests
every law. Only this module builds the concrete store and hands it to the
ingestion layer.

Output goes through ``logging`` to stderr. Exit codes:
0 success; 1 manifest, text or parse error; 2 usage error or missing
``EXEGESIS_DATABASE_URL``; 3 database error.
"""

import argparse
import logging
import os
import sys
from collections.abc import Sequence
from pathlib import Path

from exegesis.infrastructure.postgres import PostgresChunkStore, apply_schema, connect
from exegesis.ingestion.parser import ParseError
from exegesis.ingestion.ports import StorageError
from exegesis.ingestion.service import IngestResult, ingest_law
from exegesis.ingestion.source import SourceError, load_manifest

logger = logging.getLogger(__name__)

DATABASE_URL_VARIABLE = "EXEGESIS_DATABASE_URL"

EXIT_OK = 0
EXIT_DATA_ERROR = 1
EXIT_USAGE_ERROR = 2
EXIT_STORAGE_ERROR = 3


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command named in ``argv`` and return the process exit code."""
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    args = _parser().parse_args(argv)

    url = os.environ.get(DATABASE_URL_VARIABLE, "")
    if not url:
        logger.error("error: %s is not set", DATABASE_URL_VARIABLE)
        return EXIT_USAGE_ERROR

    try:
        results = _ingest(url, args.manifest, args.raw_dir)
    except (SourceError, ParseError) as error:
        logger.error("error: %s", error)
        return EXIT_DATA_ERROR
    except StorageError as error:
        logger.error("error: %s", error)
        return EXIT_STORAGE_ERROR

    logger.info(
        "total laws=%d articles=%d chunks=%d",
        len(results),
        sum(result.articles for result in results),
        sum(result.chunks for result in results),
    )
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
    return parser


def _ingest(url: str, manifest: Path, raw_dir: Path) -> list[IngestResult]:
    """Ingest every law in the manifest; the manifest is read before connecting."""
    sources = load_manifest(manifest)
    with connect(url) as conn:
        apply_schema(conn)
        store = PostgresChunkStore(conn)
        return [ingest_law(source, raw_dir, store) for source in sources]
