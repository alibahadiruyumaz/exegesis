"""The production entry point of the API: settings, start order and wiring (FR-4)."""

import json
import logging
import subprocess
import sys
import threading
import time
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import httpx2
import pytest
import uvicorn
from fake_embedder import FakeEmbedder

from exegesis.api import main as entry
from exegesis.api.app import DEFAULT_LIMITS
from exegesis.generation.ports import LLMError, LLMRequest
from exegesis.ingestion.ports import EmbeddingError

ROOT = Path(__file__).parents[2]
# Nothing listens there; no test below gets as far as a query.
SETTINGS = {
    "EXEGESIS_DATABASE_URL": "postgresql://exegesis@127.0.0.1:1/none",
    "EXEGESIS_LLM_API_KEY": "KEY-MARKER-91c4",
}


class BrokenEmbedder(FakeEmbedder):
    def embed(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        raise EmbeddingError("cannot load bge-m3 (MARKER-message)")


class OneAtATimeEmbedder(FakeEmbedder):
    """Fails if a second text arrives while one is being embedded."""

    def __init__(self) -> None:
        self._busy = threading.Lock()

    def embed(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        if not self._busy.acquire(blocking=False):
            raise EmbeddingError("two texts at once")
        try:
            time.sleep(0.05)
            return super().embed(texts)
        finally:
            self._busy.release()


class TimeoutRecorder(httpx2.BaseTransport):
    def __init__(self) -> None:
        self.timeouts: dict[str, float] = {}

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        self.timeouts = dict(request.extensions["timeout"])
        raise httpx2.ConnectError("no network in tests", request=request)


class Served:
    """Stands in for ``uvicorn.run`` and keeps what the entry point would serve."""

    def __init__(self) -> None:
        self.app: Any = None
        self.options: dict[str, Any] = {}

    def __call__(self, app: Any, **options: Any) -> None:
        self.app = app
        self.options = options


@pytest.fixture(autouse=True)
def restore_process_state() -> Iterator[None]:
    names = ("", "anthropic", "uvicorn", "uvicorn.error", "uvicorn.access")
    loggers = [logging.getLogger(name) for name in names]
    saved = [(list(item.handlers), item.level, item.propagate) for item in loggers]
    hook = sys.excepthook
    yield
    sys.excepthook = hook
    logging.captureWarnings(False)
    for item, (handlers, level, propagate) in zip(loggers, saved, strict=True):
        item.handlers = handlers
        item.setLevel(level)
        item.propagate = propagate


def start(environment: dict[str, str] | None = None) -> Served:
    served = Served()
    entry.main(environment or SETTINGS, embedder=FakeEmbedder(), serve=served)
    return served


@pytest.mark.parametrize("missing", ["EXEGESIS_DATABASE_URL", "EXEGESIS_LLM_API_KEY"])
@pytest.mark.parametrize("value", [None, "", "  "])
def test_refuses_to_start_without_a_setting(
    missing: str, value: str | None, capsys: pytest.CaptureFixture[str]
) -> None:
    environment = {**SETTINGS, missing: value} if value is not None else dict(SETTINGS)
    if value is None:
        del environment[missing]
    served = Served()

    with pytest.raises(SystemExit) as stopped:
        entry.main(environment, embedder=FakeEmbedder(), serve=served)

    assert stopped.value.code == 2
    assert served.app is None
    lines = capsys.readouterr().err.splitlines()
    assert [json.loads(line)["message"] for line in lines] == [f"error: {missing} is not set"]


def test_the_server_never_starts_when_the_model_cannot_load() -> None:
    served = Served()

    with pytest.raises(EmbeddingError):
        entry.main(SETTINGS, embedder=BrokenEmbedder(), serve=served)

    assert served.app is None


def test_a_model_that_cannot_load_ends_the_process_with_one_log_line() -> None:
    script = (
        "from exegesis.api.main import main\n"
        "from unit.test_api_main import SETTINGS, BrokenEmbedder\n"
        "main(SETTINGS, embedder=BrokenEmbedder())\n"
    )

    finished = subprocess.run(
        [sys.executable, "-c", f"import sys; sys.path.insert(0, 'tests')\n{script}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )

    assert finished.returncode == 1
    (line,) = finished.stderr.splitlines()
    assert json.loads(line)["message"].startswith("uncaught error: EmbeddingError")
    assert "MARKER" not in line
    assert finished.stdout == ""


def test_listens_on_the_loopback_interface_unless_told_otherwise() -> None:
    assert start().options["host"] == "127.0.0.1"
    assert start({**SETTINGS, "EXEGESIS_API_HOST": "0.0.0.0"}).options["host"] == "0.0.0.0"


@contextmanager
def running(served: Served) -> Iterator[httpx2.Client]:
    """A real uvicorn with the options of the entry point, on a free port."""
    options = {**served.options, "host": "127.0.0.1", "port": 0}
    server = uvicorn.Server(uvicorn.Config(served.app, **options))
    thread = threading.Thread(target=server.run)
    thread.start()
    try:
        deadline = time.monotonic() + 20
        while not server.started and time.monotonic() < deadline:
            time.sleep(0.01)
        port = server.servers[0].sockets[0].getsockname()[1]
        with httpx2.Client(base_url=f"http://127.0.0.1:{port}", trust_env=False) as client:
            yield client
    finally:
        server.should_exit = True
        thread.join(timeout=20)


def test_server_ignores_forwarded_headers() -> None:
    with running(start()) as client:
        # An invalid question counts too. A new address each time must not help.
        codes = [
            client.post("/ask", json={}, headers={"X-Forwarded-For": f"203.0.113.{n}"}).status_code
            for n in range(11)
        ]

    assert codes == [422] * 10 + [429]


def test_server_writes_every_log_line_as_json(capsys: pytest.CaptureFixture[str]) -> None:
    with running(start()) as client:
        client.get("/health", headers={"X-Request-ID": "abc-1"})

    captured = capsys.readouterr()
    lines = [json.loads(line) for line in captured.err.splitlines()]
    access = [line for line in lines if line["logger"] == "uvicorn.access"]
    assert [(line["message"], line["request_id"]) for line in access] == [
        ("GET /health 200", "abc-1")
    ]
    assert captured.out == ""


def test_the_model_call_budget_fits_the_total_limit() -> None:
    transport = TimeoutRecorder()

    with pytest.raises(LLMError):
        entry.build_llm(SETTINGS, transport).complete(LLMRequest(system="s", user="u"))

    longest_call = transport.timeouts["connect"] + transport.timeouts["read"]
    assert longest_call == DEFAULT_LIMITS.model_call_seconds
    assert DEFAULT_LIMITS.model_call_seconds < DEFAULT_LIMITS.total_seconds


def test_threshold_and_k_match_the_frozen_configuration() -> None:
    frozen = json.loads((ROOT / "eval" / "frozen.json").read_text(encoding="utf-8"))

    assert frozen["min_top_score"] == entry.MIN_TOP_SCORE
    assert frozen["k"] == entry.RETRIEVED_CHUNKS
    assert frozen["answer_config"] == entry.INDEX.value


def test_questions_are_embedded_one_at_a_time() -> None:
    embedder = entry.SerialEmbedder(OneAtATimeEmbedder())
    results: list[int] = []

    def embed() -> None:
        results.append(len(embedder.embed(["soru"])))

    threads = [threading.Thread(target=embed) for _ in range(4)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=20)

    assert results == [1] * 4
    assert embedder.identity == FakeEmbedder().identity
