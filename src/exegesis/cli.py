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

``exegesis eval --config article --answers --min-top-score X`` asks the model the
dev questions and writes a run folder under ``eval/runs/``; ``--resume`` asks
again only those that hit a provider fault. ``exegesis judge --run <folder>`` has a
second model judge the answers and writes the report. Both refuse a tree with
changes outside ``eval/runs/`` and ``eval/reports/``.

Only this module builds the concrete stores, the searches and the embedder and
hands them to the inner layers.

Output goes through ``logging`` to stderr. Exit codes:
0 success; 1 manifest, text or parse error (``eval``: gold set, nothing to
measure or report not written, or a run that is refused); 2 usage error, missing
``EXEGESIS_DATABASE_URL`` or missing model key; 3 database error; 4 embedding
error; 5 the index cannot be searched (``eval``); 6 the answer run or its judging
is incomplete (model fault, quota, call or cost limit). An error that none of these
catches is logged by ``exegesis.uncaught`` (exception types and masked frames, no
message) and the process exits with the interpreter's status 1, the same as exit
code 1 above.
"""

import argparse
import logging
import math
import os
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from exegesis.evaluation import judge as judge_prompt
from exegesis.evaluation.answer_eval import (
    Price,
    RunOutcome,
    UsageMeter,
    run_answers,
    run_judgements,
    text_sha256,
)
from exegesis.evaluation.answer_report import build_answer_report, write_answer_report
from exegesis.evaluation.gold_set import GoldItem, GoldSetError, Split, load_gold_set
from exegesis.evaluation.report import ReportError, build_report, file_sha256, write_report
from exegesis.evaluation.retrieval_eval import EvalError, RetrievalReport, run_retrieval_eval
from exegesis.evaluation.run_store import (
    JudgeIdentity,
    Manifest,
    RunError,
    check_resumable,
    create_run,
    load_answers,
    load_judgements,
    load_run_manifest,
)
from exegesis.generation import prompt as answer_prompt
from exegesis.generation.ports import LLMError, LLMProvider, PassageSource
from exegesis.infrastructure import anthropic_llm, gemini_judge
from exegesis.infrastructure.git_state import RunState, read_git_state, read_run_state
from exegesis.infrastructure.postgres import (
    ChunkIndex,
    PgVectorSearch,
    PostgresArticleEmbeddingStore,
    PostgresChunkStore,
    PostgresFixedChunkStore,
    PostgresPassageSource,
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
EXIT_INCOMPLETE = 6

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
    llm: LLMProvider | None = None,
    judge: LLMProvider | None = None,
    passages: PassageSource | None = None,
) -> int:
    """Run the command named in ``argv`` and return the process exit code.

    ``embedder`` replaces the local bge-m3 model; ``ingest --embed-articles``,
    ``ingest --chunking fixed`` and ``eval`` use it.
    ``search`` replaces the PostgreSQL vector search of ``eval``, which then needs
    no database; ``hybrid`` then needs ``text_search`` as well. ``llm``, ``judge``
    and ``passages`` replace the two models and the passage reads of the answer run.
    """
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stderr)
    install_excepthook()
    args = _parser().parse_args(argv)
    if args.command == "judge":
        return _judge_command(args, judge, passages)
    if args.command == "eval" and args.answers:
        return _answers_command(args, embedder, search, llm, passages)
    if args.command == "eval":
        if args.min_top_score is not None or args.resume is not None:
            logger.error("error: --min-top-score and --resume need --answers")
            return EXIT_USAGE_ERROR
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


def _answers_command(
    args: argparse.Namespace,
    embedder: Embedder | None,
    search: ChunkSearch | None,
    llm: LLMProvider | None,
    passages: PassageSource | None,
) -> int:
    if args.config != CHUNKING_ARTICLE:
        logger.error("error: --answers runs with --config article only")
        return EXIT_USAGE_ERROR
    if args.min_top_score is None or not math.isfinite(args.min_top_score):
        logger.error("error: --answers needs --min-top-score, a finite number")
        return EXIT_USAGE_ERROR
    url = os.environ.get(DATABASE_URL_VARIABLE, "")
    if not url and (search is None or passages is None):
        logger.error("error: %s is not set", DATABASE_URL_VARIABLE)
        return EXIT_USAGE_ERROR
    meter = UsageMeter()
    try:
        used_llm = llm or anthropic_llm.AnthropicLLM.from_environment(
            os.environ, meter.add, max_retries=anthropic_llm.EVAL_MAX_RETRIES
        )
    except LLMError as error:
        logger.error("error: %s", error)
        return EXIT_USAGE_ERROR

    def run() -> int:
        items = load_gold_set(args.gold_set)
        gold_set_sha256 = file_sha256(args.gold_set)
        state = _clean_state()
        used_embedder = _local_embedder() if embedder is None else embedder
        current = _manifest(args, used_embedder, gold_set_sha256, state)
        with _search_and_passages(url, search, passages) as (used_search, used_passages):
            if args.resume is None:
                stamp = _now().strftime("%Y%m%dT%H%M%SZ")
                folder = args.runs_dir / f"article-dev-{stamp}-{state.commit[:7]}"
                create_run(folder, current)
            else:
                folder = args.resume
                check_resumable(load_run_manifest(folder), current)
            logger.info("run: %s", folder)
            outcome = run_answers(
                folder,
                items,
                VectorRetriever(used_search, used_embedder),
                used_passages,
                used_llm,
                meter,
                _price(),
                time.monotonic,
            )
        return _log_outcome(outcome)

    return _exit_code(run)


def _judge_command(
    args: argparse.Namespace, judge: LLMProvider | None, passages: PassageSource | None
) -> int:
    url = os.environ.get(DATABASE_URL_VARIABLE, "")
    if not url and passages is None:
        logger.error("error: %s is not set", DATABASE_URL_VARIABLE)
        return EXIT_USAGE_ERROR
    meter = UsageMeter()
    try:
        used_judge = judge or gemini_judge.GeminiJudge.from_environment(os.environ, meter.add)
    except LLMError as error:
        logger.error("error: %s", error)
        return EXIT_USAGE_ERROR

    def run() -> int:
        manifest = load_run_manifest(args.run)
        items = load_gold_set(args.gold_set)
        if file_sha256(args.gold_set) != manifest.gold_set_sha256:
            raise RunError("the gold set differs from the one of the run")
        state = _clean_state()
        with _passage_source(url, passages) as used_passages:
            outcome = run_judgements(
                args.run,
                items,
                used_passages,
                used_judge,
                _judge_identity(),
                meter,
                time.monotonic,
            )
        report = build_answer_report(
            manifest,
            items,
            load_answers(args.run),
            load_judgements(args.run),
            _price(),
            commit=state.commit,
            created_at=_now(),
        )
        for path in write_answer_report(report, args.out_dir):
            logger.info("report: %s", path)
        code = _log_outcome(outcome)
        return EXIT_INCOMPLETE if report["status"] != "tam" else code

    return _exit_code(run)


def _exit_code(run: Callable[[], int]) -> int:
    """Run an answer or judge step and turn its expected errors into exit codes."""
    try:
        return run()
    except (GoldSetError, OSError, RunError, ReportError) as error:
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


@contextmanager
def _search_and_passages(
    url: str, search: ChunkSearch | None, passages: PassageSource | None
) -> Iterator[tuple[ChunkSearch, PassageSource]]:
    """Give the article search and passage reads, connecting only for what is missing."""
    if search is not None and passages is not None:
        yield search, passages
        return
    with connect(url, read_only=True) as conn:
        yield (
            search or PgVectorSearch(conn, ChunkIndex.ARTICLE),
            passages or PostgresPassageSource(conn, ChunkIndex.ARTICLE),
        )


@contextmanager
def _passage_source(url: str, passages: PassageSource | None) -> Iterator[PassageSource]:
    if passages is not None:
        yield passages
        return
    with connect(url, read_only=True) as conn:
        yield PostgresPassageSource(conn, ChunkIndex.ARTICLE)


def _clean_state() -> RunState:
    state = read_run_state()
    if not state.clean:
        raise RunError(
            "the tree has changes outside eval/runs/ and eval/reports/ (or git cannot tell)"
        )
    return state


def _manifest(
    args: argparse.Namespace, embedder: Embedder, gold_set_sha256: str, state: RunState
) -> Manifest:
    return Manifest(
        split=Split.DEV.value,
        config=args.config,
        k=EVAL_K,
        min_top_score=args.min_top_score,
        gold_set_sha256=gold_set_sha256,
        commit=state.commit,
        src_tree=state.src_tree,
        embedding_model=embedder.identity.model,
        embedding_revision=embedder.identity.revision,
        llm_model=anthropic_llm.MODEL,
        llm_settings={
            "max_tokens": anthropic_llm.MAX_TOKENS,
            "effort": anthropic_llm.OUTPUT_CONFIG["effort"],
            "thinking": "adaptive",
        },
        llm_prompt_sha256=text_sha256(answer_prompt.SYSTEM_INSTRUCTION),
        created_at=_now().strftime("%Y-%m-%dT%H:%M:%SZ"),
    )


def _judge_identity() -> JudgeIdentity:
    return JudgeIdentity(
        model=gemini_judge.MODEL,
        settings={
            "thinking_level": gemini_judge.THINKING_LEVEL,
            "max_output_tokens": gemini_judge.MAX_OUTPUT_TOKENS,
        },
        prompt_sha256=text_sha256(judge_prompt.SYSTEM_INSTRUCTION),
    )


def _price() -> Price:
    return Price(
        anthropic_llm.USD_PER_MILLION_INPUT_TOKENS, anthropic_llm.USD_PER_MILLION_OUTPUT_TOKENS
    )


def _log_outcome(outcome: RunOutcome) -> int:
    if outcome.complete:
        return EXIT_OK
    logger.error(
        "incomplete: stopped=%s failed=%s", outcome.stopped, ",".join(outcome.failed) or "none"
    )
    return EXIT_INCOMPLETE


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
    evaluate.add_argument(
        "--answers",
        action="store_true",
        help="also ask the model the dev questions (article only)",
    )
    evaluate.add_argument(
        "--min-top-score",
        type=float,
        help="refusal threshold of the answer run; required with --answers",
    )
    evaluate.add_argument("--resume", type=Path, help="run folder to continue")
    evaluate.add_argument(
        "--runs-dir",
        type=Path,
        default=Path("eval/runs"),
        help="folder for answer runs (default: %(default)s)",
    )
    judging = commands.add_parser(
        "judge",
        help="judge the answers of a run and write its report",
        description=f"Judge the answers of a dev run ({DATABASE_URL_VARIABLE}).",
    )
    judging.add_argument("--run", type=Path, required=True, help="run folder")
    judging.add_argument("--gold-set", type=Path, default=Path("eval/gold_set.jsonl"))
    judging.add_argument("--out-dir", type=Path, default=Path("eval/reports"))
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
