import asyncio
import io
import json
import logging
import threading
from collections.abc import Iterator, Sequence
from typing import Any

import httpx2
import pytest
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from fake_retriever import FakeRetriever
from fastapi.testclient import TestClient

from exegesis.api.app import create_app
from exegesis.api.logs import configure_logging
from exegesis.generation.disclaimer import DISCLAIMER
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService
from exegesis.retrieval.ports import RetrievedChunk, Retriever

# Stands for the question: it has no shape the log masking would catch.
MARKER = "MARKER-7f3a"
CHUNK = RetrievedChunk(kanun_no=4857, sira=0, articles=((4857, "17"),), score=0.9)
WEAK_CHUNK = RetrievedChunk(kanun_no=4857, sira=0, articles=((4857, "17"),), score=0.1)


def reply(madde_no: str = "17", no_source: bool = False) -> str:
    citations = [] if no_source else [{"kanun_no": 4857, "madde_no": madde_no}]
    return json.dumps({"answer": "Cevap.", "citations": citations, "no_source": no_source})


GOOD = reply()
BAD = reply(madde_no="99")
NO_SOURCE = reply(no_source=True)


def client(replies: Sequence[str] = (GOOD,), retriever: Retriever | None = None) -> TestClient:
    service = AnswerService(
        retriever=retriever or FakeRetriever([CHUNK]),
        passages=FakePassageSource({(4857, 0): "Madde 17 metni"}),
        llm=FakeLLMProvider(replies),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )
    return TestClient(create_app(service), raise_server_exceptions=False)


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


def test_an_app_without_a_service_registers_only_health() -> None:
    app = create_app()

    assert list(app.openapi()["paths"]) == ["/health"]
    assert TestClient(app).post("/ask", json={"question": "soru"}).status_code == 404


def test_answers_a_question_with_its_citations() -> None:
    response = client().post(
        "/ask", json={"question": "İhbar süresi nedir?"}, headers={"X-Request-ID": "abc-200"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "Cevap.",
        "citations": [{"kanun_no": 4857, "madde_no": "17", "snippet": "Madde 17 metni"}],
        "refused": False,
        "reason": None,
        "disclaimer": DISCLAIMER,
        "request_id": "abc-200",
    }


@pytest.mark.parametrize(
    ("replies", "chunk", "reason"),
    [
        ([], WEAK_CHUNK, "low_retrieval"),
        ([NO_SOURCE], CHUNK, "no_source"),
        ([BAD, BAD], CHUNK, "unverified"),
    ],
    ids=["low_retrieval", "no_source", "unverified"],
)
def test_a_refusal_names_its_reason_and_carries_the_disclaimer(
    replies: list[str], chunk: RetrievedChunk, reason: str
) -> None:
    response = client(replies, FakeRetriever([chunk])).post(
        "/ask", json={"question": "soru"}, headers={"X-Request-ID": "abc-200"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "answer": "",
        "citations": [],
        "refused": True,
        "reason": reason,
        "disclaimer": DISCLAIMER,
        "request_id": "abc-200",
    }


@pytest.mark.parametrize(
    "question",
    ["a", "  a \n ", "a" * 1000, "  " + "a" * 1000 + " \n "],
    ids=["1", "1 padded", "1000", "1000 padded"],
)
def test_accepts_a_question_of_1_to_1000_characters_after_trimming(question: str) -> None:
    response = client().post("/ask", json={"question": question})

    assert response.status_code == 200


@pytest.mark.parametrize(
    "question",
    ["", " \n\t ", "a" * 1001, "  " + "a" * 1001 + "  "],
    ids=["0", "only spaces", "1001", "1001 padded"],
)
def test_rejects_a_question_outside_1_to_1000_characters(question: str) -> None:
    response = client().post(
        "/ask", json={"question": question}, headers={"X-Request-ID": "abc-422"}
    )

    assert response.status_code == 422
    assert response.json() == {"error": "invalid_request", "request_id": "abc-422"}


@pytest.mark.parametrize(
    "question",
    ["\u200b\u200b", "\x00\x01", "\u2028\u2029", "\ufeff \u00ad"],
    ids=["zero width spaces", "control characters", "line separators", "BOM and soft hyphen"],
)
def test_rejects_a_question_made_only_of_control_or_format_characters(question: str) -> None:
    response = client().post(
        "/ask", json={"question": question}, headers={"X-Request-ID": "abc-422"}
    )

    assert response.status_code == 422
    assert response.json() == {"error": "invalid_request", "request_id": "abc-422"}


def test_a_question_that_starts_like_a_heading_is_still_answered() -> None:
    response = client().post("/ask", json={"question": "Soru: kıdem nedir?"})

    assert response.status_code == 200


def test_broken_json_is_a_422_that_does_not_repeat_the_input() -> None:
    response = client().post(
        "/ask",
        content=f'{{"question": "{MARKER}"',
        headers={"Content-Type": "application/json", "X-Request-ID": "abc-422"},
    )

    assert response.status_code == 422
    assert response.json() == {"error": "invalid_request", "request_id": "abc-422"}


def test_an_unreadable_body_is_a_400_that_does_not_repeat_the_input(stream: io.StringIO) -> None:
    response = client().post(
        "/ask",
        content=b'{"question": "' + MARKER.encode() + b'\xff"}',
        headers={"Content-Type": "application/json", "X-Request-ID": "abc-400"},
    )

    assert response.status_code == 400
    assert response.json() == {"error": "bad_request", "request_id": "abc-400"}
    assert MARKER not in response.text
    assert MARKER not in stream.getvalue()


def test_a_model_failure_is_a_503() -> None:
    # The provider has no reply, so it raises LLMError.
    response = client(replies=[]).post(
        "/ask", json={"question": "soru"}, headers={"X-Request-ID": "abc-503"}
    )

    assert response.status_code == 503
    assert response.json() == {"error": "service_unavailable", "request_id": "abc-503"}


class FailingRetriever:
    """Fails with the question in the exception message."""

    def retrieve(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        raise ValueError(question)


@pytest.mark.parametrize(
    ("replies", "retriever", "question", "status"),
    [
        ([GOOD], None, MARKER, 200),
        ([], FakeRetriever([WEAK_CHUNK]), MARKER, 200),
        ([NO_SOURCE], None, MARKER, 200),
        ([BAD, BAD], None, MARKER, 200),
        ([GOOD], None, MARKER * 100, 422),
        ([], None, MARKER, 503),
        ([], FailingRetriever(), MARKER, 500),
    ],
    ids=["answered", "low_retrieval", "no_source", "unverified", "422", "503", "500"],
)
def test_the_question_is_in_no_log_line(
    stream: io.StringIO,
    replies: list[str],
    retriever: Retriever | None,
    question: str,
    status: int,
) -> None:
    response = client(replies, retriever).post("/ask", json={"question": question})

    assert response.status_code == status
    assert MARKER not in stream.getvalue()


class MeetingRetriever:
    """Returns only once two requests are inside ``retrieve`` at the same time.

    A route that ran the service on the event loop could not let the second one in.
    """

    def __init__(self) -> None:
        self._barrier = threading.Barrier(2, timeout=5)

    def retrieve(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        logger = logging.getLogger("tests.retriever")
        logger.info("before %s", threading.get_ident())
        self._barrier.wait()
        logger.info("after %s", threading.get_ident())
        return [WEAK_CHUNK]


def test_slow_answers_run_side_by_side_and_keep_their_request_ids(stream: io.StringIO) -> None:
    app = client([], MeetingRetriever()).app

    async def ask_twice() -> list[httpx2.Response]:
        transport = httpx2.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx2.AsyncClient(transport=transport, base_url="http://test") as http:
            return await asyncio.gather(
                *(
                    http.post("/ask", json={"question": "soru"}, headers={"X-Request-ID": name})
                    for name in ("id-first", "id-second")
                )
            )

    responses = asyncio.run(ask_twice())

    assert [response.status_code for response in responses] == [200, 200]
    lines: list[dict[str, Any]] = [json.loads(line) for line in stream.getvalue().splitlines()]
    ids_by_thread: dict[str, list[str]] = {}
    for line in lines:
        if line["logger"] == "tests.retriever":
            thread = line["message"].split()[1]
            ids_by_thread.setdefault(thread, []).append(line["request_id"])
    assert sorted(ids_by_thread.values()) == [["id-first"] * 2, ["id-second"] * 2]
