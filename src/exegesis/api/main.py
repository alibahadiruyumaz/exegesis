"""Production entry point of the API: ``python -m exegesis.api.main``.

A composition root, like ``exegesis.cli``: it builds the retriever (baseline B, ADR-0002),
the passage source, the model adapter and the embedder, and hands them to ``create_app``.

Settings come from the environment: ``EXEGESIS_DATABASE_URL`` and ``EXEGESIS_LLM_API_KEY``
are required (exit code 2 without them), ``EXEGESIS_API_HOST`` is optional.

The embedding model is loaded before the server starts. An error there is uncaught on
purpose: the hook logs it in one line and the process ends with exit code 1. Inside the
server's own startup, uvicorn would catch it and log the traceback.
"""

import logging
import os
import sys
import threading
from collections.abc import Callable, Mapping, Sequence
from typing import Any

import httpx2
import uvicorn
from fastapi import FastAPI

from exegesis.api.app import create_app
from exegesis.api.logs import configure_logging
from exegesis.generation.models import Answer
from exegesis.generation.ports import LLMProvider
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService
from exegesis.infrastructure.anthropic_llm import API_KEY_VARIABLE, AnthropicLLM
from exegesis.infrastructure.bge_m3 import BgeM3Embedder
from exegesis.infrastructure.postgres import (
    ChunkIndex,
    PgVectorSearch,
    PostgresPassageSource,
    connect_for_question,
)
from exegesis.ingestion.ports import Embedder, EmbeddingIdentity
from exegesis.retrieval.vector import VectorRetriever
from exegesis.uncaught import install_excepthook

logger = logging.getLogger(__name__)

DATABASE_URL_VARIABLE = "EXEGESIS_DATABASE_URL"
HOST_VARIABLE = "EXEGESIS_API_HOST"
DEFAULT_HOST = "127.0.0.1"
PORT = 8000

EXIT_USAGE_ERROR = 2

# The configuration the test split was measured with (eval/frozen.json).
INDEX = ChunkIndex.ARTICLE
MIN_TOP_SCORE = 0.46
RETRIEVED_CHUNKS = 5

# With the adapter's connect timeout this is AnswerLimits.model_call_seconds (ADR-0007).
LLM_TIMEOUT_SECONDS = 15.0


class SerialEmbedder:
    """Embeds one text at a time, so concurrent questions share one model and its memory."""

    def __init__(self, inner: Embedder) -> None:
        self._inner = inner
        self._lock = threading.Lock()

    @property
    def identity(self) -> EmbeddingIdentity:
        return self._inner.identity

    def embed(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        with self._lock:
            return self._inner.embed(texts)


class DatabaseAnswers:
    """Answers each question over a connection of its own.

    A connection kept open would stay broken after the database restarts.
    """

    def __init__(self, database_url: str, embedder: Embedder, llm: LLMProvider) -> None:
        self._database_url = database_url
        self._embedder = embedder
        self._llm = llm

    def answer(self, question: str, may_call_model: Callable[[], bool] | None = None) -> Answer:
        with connect_for_question(self._database_url) as conn:
            service = AnswerService(
                retriever=VectorRetriever(PgVectorSearch(conn, INDEX), self._embedder),
                passages=PostgresPassageSource(conn, INDEX),
                llm=self._llm,
                policy=RefusalPolicy(MIN_TOP_SCORE),
                k=RETRIEVED_CHUNKS,
            )
            return service.answer(question, may_call_model)


def build_llm(
    environment: Mapping[str, str], transport: httpx2.BaseTransport | None = None
) -> AnthropicLLM:
    """``transport`` replaces the network in tests."""
    return AnthropicLLM.from_environment(
        environment, transport=transport, timeout_seconds=LLM_TIMEOUT_SECONDS
    )


def build_app(database_url: str, embedder: Embedder, llm: LLMProvider) -> FastAPI:
    return create_app(DatabaseAnswers(database_url, embedder, llm))


def main(
    environment: Mapping[str, str] = os.environ,
    embedder: Embedder | None = None,
    serve: Callable[..., Any] = uvicorn.run,
) -> None:
    """Check the settings, load the model, then serve. ``serve`` replaces uvicorn in tests."""
    configure_logging()
    install_excepthook()
    database_url = _required(environment, DATABASE_URL_VARIABLE)
    _required(environment, API_KEY_VARIABLE)
    llm = build_llm(environment)

    model = SerialEmbedder(embedder or BgeM3Embedder())
    model.embed(["ısınma"])  # loads the model; the vector is not used

    serve(
        build_app(database_url, model, llm),
        host=environment.get(HOST_VARIABLE) or DEFAULT_HOST,
        port=PORT,
        # The rate limit counts the address of the connection, never a header (ADR-0007).
        proxy_headers=False,
        # uvicorn's own logging setup would replace the JSON handler.
        log_config=None,
    )


def _required(environment: Mapping[str, str], name: str) -> str:
    value = environment.get(name, "")
    if not value.strip():
        logger.error("error: %s is not set", name)
        sys.exit(EXIT_USAGE_ERROR)
    return value


if __name__ == "__main__":
    main()
