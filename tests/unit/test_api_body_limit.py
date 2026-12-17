import asyncio
import io
import json
import logging
from collections.abc import Iterator
from typing import Any

import pytest
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from fake_retriever import FakeRetriever
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.types import Message, Receive, Scope, Send

from exegesis.api.app import MAX_BODY_BYTES, create_app
from exegesis.api.body_limit import BodyLimitMiddleware
from exegesis.api.logs import configure_logging
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService

# Stands for the question: it has no shape the log masking would catch.
MARKER = "MARKER-7f3a"
JSON = {"Content-Type": "application/json"}


def build_app() -> FastAPI:
    # Nothing is retrieved, so every question is refused without a model call.
    service = AnswerService(
        retriever=FakeRetriever([]),
        passages=FakePassageSource({}),
        llm=FakeLLMProvider([]),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )
    return create_app(service)


def client(app: FastAPI) -> TestClient:
    return TestClient(app, raise_server_exceptions=False)


def body_of(size: int, question: str = "soru") -> bytes:
    """A valid JSON body of exactly ``size`` bytes: trailing whitespace is legal JSON."""
    base = json.dumps({"question": question}).encode()
    assert len(base) <= size
    return base + b" " * (size - len(base))


@pytest.fixture(autouse=True)
def restore_logging() -> Iterator[None]:
    names = ("", "uvicorn", "uvicorn.error", "uvicorn.access")
    loggers = [logging.getLogger(name) for name in names]
    saved = [(list(item.handlers), item.level, item.propagate) for item in loggers]
    yield
    logging.captureWarnings(False)
    for item, (handlers, level, propagate) in zip(loggers, saved, strict=True):
        item.handlers = handlers
        item.setLevel(level)
        item.propagate = propagate


@pytest.fixture
def stream() -> io.StringIO:
    output = io.StringIO()
    configure_logging(output)
    logging.getLogger().setLevel(logging.DEBUG)
    return output


async def call_asgi(
    app: Any,
    headers: list[tuple[bytes, bytes]],
    chunks: list[bytes],
    path: str = "/ask",
    method: str = "POST",
) -> tuple[int, dict[str, Any]]:
    """Drive an ASGI app directly, so headers a real server would refuse can be sent."""
    scope: Scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": headers,
        "client": ("203.0.113.7", 50000),
        "server": ("testserver", 80),
    }
    pending = list(chunks)

    async def receive() -> Message:
        if pending:
            chunk = pending.pop(0)
            return {"type": "http.request", "body": chunk, "more_body": bool(pending)}
        return {"type": "http.request", "body": b"", "more_body": False}

    sent: list[Message] = []

    async def send(message: Message) -> None:
        sent.append(message)

    await app(scope, receive, send)
    status = next(m["status"] for m in sent if m["type"] == "http.response.start")
    raw = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    return status, json.loads(raw) if raw else {}


def test_a_body_at_the_limit_is_accepted() -> None:
    response = client(build_app()).post("/ask", content=body_of(MAX_BODY_BYTES), headers=JSON)

    assert response.status_code == 200


def test_a_body_one_byte_over_the_limit_is_a_413() -> None:
    response = client(build_app()).post("/ask", content=body_of(MAX_BODY_BYTES + 1), headers=JSON)

    assert response.status_code == 413


def test_the_413_has_the_shared_error_body_and_the_request_id() -> None:
    headers = {**JSON, "X-Request-ID": "abc-413"}
    response = client(build_app()).post(
        "/ask", content=body_of(MAX_BODY_BYTES + 1), headers=headers
    )

    assert response.json() == {"error": "payload_too_large", "request_id": "abc-413"}
    assert response.headers["X-Request-ID"] == "abc-413"
    assert response.headers["Connection"] == "close"


def test_an_oversized_content_length_is_rejected_before_the_app_or_the_body_is_touched() -> None:
    async def app_that_must_not_run(scope: Scope, receive: Receive, send: Send) -> None:
        raise AssertionError("the application was called")

    async def receive_that_must_not_run() -> Message:
        raise AssertionError("the body was read")

    middleware = BodyLimitMiddleware(app_that_must_not_run, max_bytes=100)
    scope: Scope = {
        "type": "http",
        "method": "POST",
        "path": "/ask",
        "headers": [(b"content-length", b"101")],
    }
    sent: list[Message] = []

    async def send(message: Message) -> None:
        sent.append(message)

    asyncio.run(middleware(scope, receive_that_must_not_run, send))

    assert sent[0]["status"] == 413


def test_a_chunked_body_without_content_length_is_cut_off_at_the_limit() -> None:
    def chunks() -> Iterator[bytes]:
        for _ in range(MAX_BODY_BYTES // 1024 + 1):
            yield b" " * 1024

    response = client(build_app()).post("/ask", content=chunks(), headers=JSON)

    assert response.status_code == 413
    assert response.json()["error"] == "payload_too_large"


def test_a_chunked_body_exactly_at_the_limit_is_accepted() -> None:
    body = body_of(MAX_BODY_BYTES)

    def chunks() -> Iterator[bytes]:
        for start in range(0, len(body), 1024):
            yield body[start : start + 1024]

    assert client(build_app()).post("/ask", content=chunks(), headers=JSON).status_code == 200


def test_a_small_content_length_cannot_hide_a_large_body() -> None:
    status, body = asyncio.run(
        call_asgi(
            build_app(),
            [(b"content-type", b"application/json"), (b"content-length", b"10")],
            [b" " * 4096] * 5,
        )
    )

    assert status == 413
    assert body["error"] == "payload_too_large"


def test_an_oversized_request_still_counts_against_the_rate_limit() -> None:
    http = client(build_app())
    statuses = [
        http.post("/ask", content=body_of(MAX_BODY_BYTES + 1), headers=JSON).status_code
        for _ in range(11)
    ]

    assert statuses == [413] * 10 + [429]


def test_a_question_of_the_longest_allowed_length_in_its_widest_escaped_form_is_accepted() -> None:
    body = json.dumps({"question": "😀" * 1000}, ensure_ascii=True).encode()
    assert len(body) > 12000

    response = client(build_app()).post("/ask", content=body, headers=JSON)

    assert response.status_code == 200


@pytest.mark.parametrize("value", [b"abc", b"-1", b"", b"1e9", b"1.5", b" 12", b"\xb2"])
def test_a_content_length_that_is_not_a_number_is_not_a_500(value: bytes) -> None:
    status, _ = asyncio.run(
        call_asgi(
            build_app(),
            [(b"content-type", b"application/json"), (b"content-length", value)],
            [],
        )
    )

    assert status == 422


def test_a_request_that_is_not_http_is_passed_on_untouched() -> None:
    sent: list[Message] = []

    async def inner(scope: Scope, receive: Receive, send: Send) -> None:
        await send({"type": "websocket.close"})

    async def send(message: Message) -> None:
        sent.append(message)

    async def receive() -> Message:
        raise AssertionError("nothing is read")

    scope: Scope = {"type": "websocket", "headers": [(b"content-length", b"999999")]}
    asyncio.run(BodyLimitMiddleware(inner, max_bytes=100)(scope, receive, send))

    assert sent == [{"type": "websocket.close"}]


def test_a_content_length_of_thousands_of_digits_is_a_413() -> None:
    status, body = asyncio.run(
        call_asgi(
            build_app(),
            [(b"content-type", b"application/json"), (b"content-length", b"9" * 5000)],
            [],
        )
    )

    assert status == 413
    assert body["error"] == "payload_too_large"


@pytest.mark.parametrize("with_service", [True, False], ids=["with ask", "without ask"])
def test_an_oversized_content_length_is_a_413_on_every_path(with_service: bool) -> None:
    app = build_app() if with_service else create_app()

    response = client(app).request("GET", "/health", content=b" " * (MAX_BODY_BYTES + 1))

    assert response.status_code == 413
    assert response.json()["error"] == "payload_too_large"


def test_the_body_and_its_size_are_neither_echoed_nor_logged(stream: io.StringIO) -> None:
    body = body_of(MAX_BODY_BYTES + 1, question=MARKER)
    response = client(build_app()).post("/ask", content=body, headers=JSON)

    assert response.status_code == 413
    assert MARKER not in response.text
    lines = [json.loads(line) for line in stream.getvalue().splitlines() if line.strip()]
    messages = [line["message"] for line in lines]
    # Positive control: the request was logged, so the checks below look at something.
    assert any("413" in message for message in messages)
    assert all(MARKER not in message for message in messages)
    assert all(str(len(body)) not in message for message in messages)
