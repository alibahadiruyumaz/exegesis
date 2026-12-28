import asyncio
import inspect
import io
import logging
import time
from collections.abc import Iterator

import httpx2
import pytest
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from fake_retriever import FakeRetriever
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.types import Receive, Scope, Send

from exegesis.api import app as app_module
from exegesis.api.app import create_app
from exegesis.api.logs import configure_logging
from exegesis.api.rate_limit import SlidingWindowLimiter
from exegesis.api.time_limit import AnswerLimits
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService

# Stands for the question: it has no shape the log masking would catch.
MARKER = "MARKER-7f3a"
# A documentation address: the log masking does not hide it, so the test can look for it.
ADDRESS = "203.0.113.7"


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def build_app(clock: Clock | None = None, limits: AnswerLimits | None = None) -> FastAPI:
    # Nothing is retrieved, so every question is refused without a model call.
    service = AnswerService(
        retriever=FakeRetriever([]),
        passages=FakePassageSource({}),
        llm=FakeLLMProvider([]),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )
    return create_app(service, clock=clock or Clock(), limits=limits or AnswerLimits())


def client(app: FastAPI, address: str = ADDRESS) -> TestClient:
    return TestClient(app, client=(address, 50000), raise_server_exceptions=False)


def ask(http: TestClient, **headers: str) -> int:
    return http.post("/ask", json={"question": "soru"}, headers=headers).status_code


def use_up(http: TestClient, count: int = 10) -> None:
    assert [ask(http) for _ in range(count)] == [200] * count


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


def test_the_eleventh_request_in_a_minute_is_a_429() -> None:
    http = client(build_app())
    use_up(http)

    response = http.post("/ask", json={"question": "soru"}, headers={"X-Request-ID": "abc-429"})

    assert response.status_code == 429
    assert response.json() == {"error": "too_many_requests", "request_id": "abc-429"}
    assert response.headers["Retry-After"] == "60"
    assert response.headers["X-Request-ID"] == "abc-429"


def test_a_request_passes_again_once_retry_after_has_gone_by() -> None:
    clock = Clock()
    http = client(build_app(clock))
    use_up(http)
    wait = int(http.post("/ask", json={"question": "soru"}).headers["Retry-After"])

    clock.now += wait - 1
    assert ask(http) == 429
    clock.now += 1
    assert ask(http) == 200


def test_retry_after_is_rounded_up_to_at_least_one_second() -> None:
    clock = Clock()
    http = client(build_app(clock))
    use_up(http)
    clock.now += 59.999

    response = http.post("/ask", json={"question": "soru"})

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "1"


def test_the_window_slides_instead_of_restarting_each_minute() -> None:
    clock = Clock()
    http = client(build_app(clock))
    use_up(http, 5)
    clock.now += 30
    use_up(http, 5)
    clock.now += 30
    use_up(http, 5)

    response = http.post("/ask", json={"question": "soru"})

    assert response.status_code == 429
    assert response.headers["Retry-After"] == "30"


def test_a_rejected_request_does_not_count() -> None:
    clock = Clock()
    http = client(build_app(clock))
    use_up(http)
    clock.now += 30
    assert [ask(http) for _ in range(5)] == [429] * 5

    clock.now += 30

    use_up(http)


def test_each_address_is_counted_on_its_own() -> None:
    app = build_app()
    use_up(client(app, "203.0.113.1"))

    assert ask(client(app, "203.0.113.1")) == 429
    use_up(client(app, "203.0.113.2"))


def test_a_forged_x_forwarded_for_does_not_get_past_the_limit() -> None:
    http = client(build_app())
    use_up(http)

    assert ask(http, **{"X-Forwarded-For": "198.51.100.9"}) == 429


def test_health_is_neither_limited_nor_counted() -> None:
    http = client(build_app())

    assert [http.get("/health").status_code for _ in range(20)] == [200] * 20

    use_up(http)
    assert http.get("/health").status_code == 200


@pytest.mark.parametrize(
    ("method", "body", "status"),
    [
        ("POST", b'{"question": ""}', 422),
        ("POST", b'{"question": "soru"', 422),
        ("POST", b'{"question": "\xff"}', 400),
        ("GET", b"", 405),
    ],
    ids=["invalid question", "broken json", "unreadable body", "wrong method"],
)
def test_a_request_that_is_not_answered_still_counts(method: str, body: bytes, status: int) -> None:
    http = client(build_app())
    headers = {"Content-Type": "application/json"}
    statuses = [
        http.request(method, "/ask", content=body, headers=headers).status_code for _ in range(10)
    ]

    assert statuses == [status] * 10
    assert ask(http) == 429


def test_the_limit_holds_behind_a_root_path() -> None:
    http = TestClient(build_app(), root_path="/api")
    statuses = [http.post("/api/ask", json={"question": "soru"}).status_code for _ in range(11)]

    assert statuses == [200] * 10 + [429]


def test_requests_without_a_client_address_share_one_limit() -> None:
    app = build_app()

    async def without_address(scope: Scope, receive: Receive, send: Send) -> None:
        await app({**scope, "client": None}, receive, send)

    statuses = [ask(TestClient(without_address)) for _ in range(11)]

    assert statuses == [200] * 10 + [429]


def test_concurrent_requests_are_counted_exactly() -> None:
    # With fewer slots than accepted requests, slow workers would turn some 200s into 503s.
    app = build_app(limits=AnswerLimits(slots=10))

    async def ask_at_once() -> list[int]:
        transport = httpx2.ASGITransport(app=app)
        async with httpx2.AsyncClient(transport=transport, base_url="http://test") as http:
            responses = await asyncio.gather(
                *(http.post("/ask", json={"question": "soru"}) for _ in range(25))
            )
        return sorted(response.status_code for response in responses)

    assert asyncio.run(ask_at_once()) == [200] * 10 + [429] * 15


def test_an_error_inside_the_limiter_is_a_500_with_the_request_id() -> None:
    def broken_clock() -> float:
        raise RuntimeError("clock failed")

    service = AnswerService(
        retriever=FakeRetriever([]),
        passages=FakePassageSource({}),
        llm=FakeLLMProvider([]),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )
    http = client(create_app(service, clock=broken_clock))

    response = http.post("/ask", json={"question": "soru"}, headers={"X-Request-ID": "abc-500"})

    assert response.status_code == 500
    assert response.json() == {"error": "internal_error", "request_id": "abc-500"}
    assert response.headers["X-Request-ID"] == "abc-500"


def test_a_rejected_request_logs_neither_the_question_nor_the_address(
    stream: io.StringIO,
) -> None:
    http = client(build_app())
    use_up(http)

    response = http.post("/ask", json={"question": MARKER})

    assert response.status_code == 429
    assert MARKER not in stream.getvalue()
    assert ADDRESS not in stream.getvalue()


def test_expired_addresses_are_forgotten_at_most_once_a_minute() -> None:
    clock = Clock()
    limiter = SlidingWindowLimiter(limit=10, window=60, clock=clock, max_keys=10)
    start = clock.now

    def request_at(seconds: float, address: str) -> int:
        clock.now = start + seconds
        limiter.acquire(address)
        return len(limiter)

    assert request_at(0, "first") == 1
    assert request_at(30, "second") == 2
    assert request_at(59, "third") == 3
    # A minute after the last sweep: "first" has expired.
    assert request_at(60, "third") == 2
    # "second" expires now, but the next sweep is not due yet.
    assert request_at(90, "third") == 2
    assert request_at(120, "third") == 1


def test_the_default_clock_is_monotonic() -> None:
    assert inspect.signature(create_app).parameters["clock"].default is time.monotonic


def full_app(monkeypatch: pytest.MonkeyPatch, clock: Clock) -> FastAPI:
    """An app that remembers two addresses, both already taken."""
    monkeypatch.setattr(app_module, "MAX_TRACKED_ADDRESSES", 2)
    app = build_app(clock)
    assert [ask(client(app, address)) for address in ("203.0.113.1", "203.0.113.2")] == [200, 200]
    return app


def test_a_new_address_is_refused_while_the_table_is_full(monkeypatch: pytest.MonkeyPatch) -> None:
    clock = Clock()
    app = full_app(monkeypatch, clock)
    clock.now += 10

    response = client(app, "203.0.113.3").post("/ask", json={"question": "soru"})

    assert response.status_code == 429
    assert response.json()["error"] == "too_many_requests"
    assert response.headers["Retry-After"] == "50"


def test_a_known_address_passes_while_the_table_is_full(monkeypatch: pytest.MonkeyPatch) -> None:
    app = full_app(monkeypatch, Clock())

    assert ask(client(app, "203.0.113.1")) == 200


def test_a_new_address_gets_in_after_retry_after_once_the_others_expired(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = Clock()
    app = full_app(monkeypatch, clock)
    newcomer = client(app, "203.0.113.3")
    clock.now += 10
    refused = newcomer.post("/ask", json={"question": "soru"})
    assert refused.status_code == 429

    clock.now += int(refused.headers["Retry-After"])

    assert ask(newcomer) == 200


def test_retry_after_does_not_promise_room_while_the_others_stay_active(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock = Clock()
    app = full_app(monkeypatch, clock)
    newcomer = client(app, "203.0.113.3")
    clock.now += 30
    assert [ask(client(app, address)) for address in ("203.0.113.1", "203.0.113.2")] == [200, 200]
    refused = newcomer.post("/ask", json={"question": "soru"})
    assert refused.status_code == 429

    clock.now += int(refused.headers["Retry-After"])

    assert ask(newcomer) == 429


def test_the_app_remembers_ten_thousand_addresses() -> None:
    assert app_module.MAX_TRACKED_ADDRESSES == 10_000


def test_a_refused_new_address_is_not_remembered() -> None:
    limiter = SlidingWindowLimiter(limit=10, window=60, clock=Clock(), max_keys=2)
    limiter.acquire("first")
    limiter.acquire("second")

    assert limiter.acquire("third") == 60
    assert len(limiter) == 2


def test_the_wait_for_a_full_table_is_between_one_and_sixty_seconds() -> None:
    clock = Clock()
    # At this reading (start + 60) - start is a hair over 60, which would round up to 61.
    start = clock.now = 8161.962517661547
    limiter = SlidingWindowLimiter(limit=10, window=60, clock=clock, max_keys=1)
    limiter.acquire("first")

    assert limiter.acquire("second") == 60
    clock.now = start + 59.999
    assert limiter.acquire("second") == 1
