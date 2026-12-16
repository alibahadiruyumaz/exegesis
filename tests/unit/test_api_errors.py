import asyncio
import io
import json
import logging
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.testclient import TestClient
from pydantic import BaseModel, Field
from starlette.types import ASGIApp, Message, Scope

from exegesis.api.app import create_app
from exegesis.api.errors import UnhandledErrorMiddleware
from exegesis.api.logs import configure_logging
from exegesis.generation.ports import LLMError
from exegesis.ingestion.ports import EmbeddingError, StorageError
from exegesis.retrieval.ports import RetrievalError

# Stands for a question or a secret: it has no shape the log masking would catch.
MARKER = "MARKER-7f3a"
ERROR_LOGGER = "exegesis.api.errors"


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
    return output


def error_records(stream: io.StringIO) -> list[dict[str, Any]]:
    lines = [json.loads(line) for line in stream.getvalue().splitlines()]
    return [line for line in lines if line["logger"] == ERROR_LOGGER]


class Body(BaseModel):
    question: str = Field(max_length=20)


def failing_app(error: Exception | None = None) -> FastAPI:
    app = create_app()

    @app.get("/boom")
    def boom() -> None:
        raise error or ValueError(MARKER)

    @app.post("/echo")
    def echo(body: Body) -> None:
        pass

    @app.get("/stream")
    def stream_then_fail() -> StreamingResponse:
        def chunks() -> Iterator[str]:
            yield "first"
            raise RuntimeError(MARKER)

        return StreamingResponse(chunks())

    return app


def test_an_unexpected_error_becomes_a_500_with_the_request_id(stream: io.StringIO) -> None:
    client = TestClient(failing_app(), raise_server_exceptions=False)

    response = client.get("/boom", headers={"X-Request-ID": "abc-500"})

    assert response.status_code == 500
    assert response.headers.get_list("X-Request-ID") == ["abc-500"]
    assert response.json() == {"error": "internal_error", "request_id": "abc-500"}


def test_an_unexpected_error_does_not_leave_the_application(stream: io.StringIO) -> None:
    # The test client re-raises whatever leaves the app; uvicorn would log it without an id.
    client = TestClient(failing_app())

    assert client.get("/boom").status_code == 500


def test_the_500_log_line_has_the_request_id_and_no_message(stream: io.StringIO) -> None:
    client = TestClient(failing_app(), raise_server_exceptions=False)

    client.get("/boom", headers={"X-Request-ID": "abc-500"})

    (record,) = error_records(stream)
    assert record["level"] == "ERROR"
    assert record["request_id"] == "abc-500"
    assert [item["type"] for item in record["exception"]] == ["ValueError"]
    assert any("in boom" in frame for frame in record["exception"][0]["frames"])
    assert MARKER not in stream.getvalue()


@pytest.mark.parametrize("error_type", [LLMError, RetrievalError, StorageError, EmbeddingError])
def test_an_unavailable_dependency_becomes_a_503(
    stream: io.StringIO, error_type: type[Exception]
) -> None:
    client = TestClient(failing_app(error_type(MARKER)))

    response = client.get("/boom", headers={"X-Request-ID": "abc-503"})

    assert response.status_code == 503
    assert response.headers["X-Request-ID"] == "abc-503"
    assert response.json() == {"error": "service_unavailable", "request_id": "abc-503"}
    (record,) = error_records(stream)
    assert record["level"] == "ERROR"
    assert record["request_id"] == "abc-503"
    assert [item["type"] for item in record["exception"]] == [error_type.__name__]
    assert MARKER not in stream.getvalue()


@pytest.mark.parametrize(
    "content",
    [
        json.dumps({"question": MARKER * 3}),
        json.dumps({"question": [MARKER]}),
        json.dumps({"other": MARKER}),
        f'{{"question": "{MARKER}"',
    ],
    ids=["too long", "wrong type", "missing field", "broken json"],
)
def test_an_invalid_request_is_not_echoed_back_or_logged(stream: io.StringIO, content: str) -> None:
    client = TestClient(failing_app())

    response = client.post(
        "/echo",
        content=content,
        headers={"Content-Type": "application/json", "X-Request-ID": "abc-422"},
    )

    assert response.status_code == 422
    assert response.headers["X-Request-ID"] == "abc-422"
    assert response.json() == {"error": "invalid_request", "request_id": "abc-422"}
    assert MARKER not in stream.getvalue()


def test_an_unknown_path_is_a_404_with_the_common_body() -> None:
    client = TestClient(create_app())

    response = client.get("/missing", headers={"X-Request-ID": "abc-404"})

    assert response.status_code == 404
    assert response.json() == {"error": "not_found", "request_id": "abc-404"}


def test_a_wrong_method_is_a_405_that_still_names_the_allowed_one() -> None:
    client = TestClient(create_app())

    response = client.post("/health", headers={"X-Request-ID": "abc-405"})

    assert response.status_code == 405
    assert response.headers["Allow"] == "GET"
    assert response.json() == {"error": "method_not_allowed", "request_id": "abc-405"}


def test_an_error_after_the_response_started_is_raised_again(stream: io.StringIO) -> None:
    client = TestClient(failing_app())

    with pytest.raises(RuntimeError):
        client.get("/stream")

    assert error_records(stream) == []


HTTP_SCOPE: Scope = {"type": "http"}


def run_middleware(app: ASGIApp, scope: Scope, sent: list[Message]) -> None:
    async def receive() -> Message:
        return {"type": "http.request"}

    async def send(message: Message) -> None:
        sent.append(message)

    async def run() -> None:
        await UnhandledErrorMiddleware(app)(scope, receive, send)

    asyncio.run(run())


def test_a_cancelled_request_is_not_turned_into_a_500() -> None:
    async def cancelled(scope: Scope, receive: object, send: object) -> None:
        raise asyncio.CancelledError

    sent: list[Message] = []

    with pytest.raises(asyncio.CancelledError):
        run_middleware(cancelled, HTTP_SCOPE, sent)

    assert sent == []


def test_a_failed_startup_is_not_answered_as_a_request() -> None:
    async def failing_startup(scope: Scope, receive: object, send: object) -> None:
        raise RuntimeError(MARKER)

    sent: list[Message] = []

    with pytest.raises(RuntimeError):
        run_middleware(failing_startup, {"type": "lifespan"}, sent)

    assert sent == []
