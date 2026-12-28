import asyncio
import io
import json
import logging
import uuid
from collections.abc import Iterator
from typing import Any

import httpx2
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from exegesis.api.app import create_app
from exegesis.api.logs import configure_logging

logger = logging.getLogger("exegesis.sample")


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


def records(stream: io.StringIO) -> list[dict[str, Any]]:
    # Only our logger: the HTTP client used by the tests logs its own lines.
    lines = [json.loads(line) for line in stream.getvalue().splitlines()]
    return [line for line in lines if line["logger"] == logger.name]


def logging_app() -> FastAPI:
    app = create_app()

    @app.get("/sync")
    def sync_route() -> None:
        # A sync route runs in a worker thread; the id has to follow it there.
        logger.info("in sync route")

    @app.get("/async")
    async def async_route() -> None:
        logger.info("in async route")

    return app


def is_new_id(value: str) -> bool:
    return str(uuid.UUID(value)) == value and uuid.UUID(value).version == 4


def test_response_carries_a_new_request_id_when_none_is_sent() -> None:
    client = TestClient(create_app())

    first = client.get("/health").headers["X-Request-ID"]
    second = client.get("/health").headers["X-Request-ID"]

    assert is_new_id(first)
    assert is_new_id(second)
    assert first != second


@pytest.mark.parametrize("value", ["Abc-123", "a" * 64])
def test_keeps_a_valid_incoming_request_id(value: str) -> None:
    client = TestClient(create_app())

    response = client.get("/health", headers={"X-Request-ID": value})

    assert response.headers.get_list("X-Request-ID") == [value]


@pytest.mark.parametrize(
    "value",
    [b"", b"a" * 65, b"has space", b"under_score", b"abc;def", b"abc\n", "kimliğ".encode()],
    ids=["empty", "too long", "space", "underscore", "semicolon", "newline", "non-ascii"],
)
def test_replaces_an_invalid_incoming_request_id(value: bytes) -> None:
    client = TestClient(create_app())

    response = client.get("/health", headers=[(b"X-Request-ID", value)])

    assert is_new_id(response.headers["X-Request-ID"])


def test_an_error_response_from_routing_carries_the_request_id() -> None:
    client = TestClient(create_app())

    response = client.get("/missing", headers={"X-Request-ID": "abc-404"})

    assert response.status_code == 404
    assert response.headers["X-Request-ID"] == "abc-404"


@pytest.mark.parametrize("path", ["/sync", "/async"])
def test_log_lines_of_a_request_carry_its_id(stream: io.StringIO, path: str) -> None:
    client = TestClient(logging_app())

    client.get(path, headers={"X-Request-ID": "abc-123"})

    assert [record["request_id"] for record in records(stream)] == ["abc-123"]


def test_log_lines_carry_the_generated_id_of_the_response(stream: io.StringIO) -> None:
    client = TestClient(logging_app())

    response = client.get("/sync")

    assert records(stream)[0]["request_id"] == response.headers["X-Request-ID"]


@pytest.mark.parametrize("value", ["05321234567", "sk-AUDITH5abcdefgh"], ids=["phone", "api key"])
def test_replaces_a_request_id_that_looks_like_a_secret(stream: io.StringIO, value: str) -> None:
    client = TestClient(logging_app())

    response = client.get("/sync", headers={"X-Request-ID": value})

    returned = response.headers["X-Request-ID"]
    assert value not in returned
    assert value not in stream.getvalue()
    assert is_new_id(returned)
    assert [record["request_id"] for record in records(stream)] == [returned]


@pytest.mark.parametrize("value", ["3f2b8c1e-7a4d-4e9b-9c6f-1d2e3a4b5c6d", "req-123"])
def test_keeps_an_ordinary_request_id_in_the_response_and_the_log(
    stream: io.StringIO, value: str
) -> None:
    client = TestClient(logging_app())

    response = client.get("/sync", headers={"X-Request-ID": value})

    assert response.headers["X-Request-ID"] == value
    assert [record["request_id"] for record in records(stream)] == [value]


def test_log_lines_outside_a_request_have_no_request_id(stream: io.StringIO) -> None:
    async def run() -> None:
        # The request and the line after it share one context, so a leftover id would show.
        transport = httpx2.ASGITransport(app=logging_app())
        async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
            await client.get("/async", headers={"X-Request-ID": "abc-123"})
        logger.info("after the request")

    asyncio.run(run())

    assert "request_id" not in records(stream)[-1]


def test_a_record_that_cannot_be_formatted_keeps_the_request_id(stream: io.StringIO) -> None:
    app = create_app()

    @app.get("/broken")
    def broken() -> None:
        # pytest's own handlers would raise on this record; a real run does not have them.
        del logging.getLogger().handlers[1:]
        logger.error("code=%d", "not a number")

    TestClient(app).get("/broken", headers={"X-Request-ID": "abc-123"})

    (record,) = records(stream)
    assert record["message"] == "log record could not be formatted"
    assert record["request_id"] == "abc-123"


def test_concurrent_requests_do_not_mix_their_ids(stream: io.StringIO) -> None:
    app = create_app()

    async def run() -> list[httpx2.Response]:
        # Both requests are inside before either logs, and neither ends before both have logged.
        both_inside = asyncio.Barrier(2)
        both_logged = asyncio.Barrier(2)

        @app.get("/wait/{name}")
        async def wait(name: str) -> None:
            await asyncio.wait_for(both_inside.wait(), timeout=5)
            logger.info("route %s", name)
            await asyncio.wait_for(both_logged.wait(), timeout=5)

        transport = httpx2.ASGITransport(app=app)
        async with httpx2.AsyncClient(transport=transport, base_url="http://test") as client:
            return await asyncio.gather(
                client.get("/wait/first", headers={"X-Request-ID": "id-first"}),
                client.get("/wait/second", headers={"X-Request-ID": "id-second"}),
            )

    first, second = asyncio.run(run())

    assert first.headers["X-Request-ID"] == "id-first"
    assert second.headers["X-Request-ID"] == "id-second"
    assert {record["message"]: record["request_id"] for record in records(stream)} == {
        "route first": "id-first",
        "route second": "id-second",
    }


def test_lifespan_events_pass_through_the_middleware() -> None:
    with TestClient(create_app()) as client:
        assert client.get("/health").status_code == 200
