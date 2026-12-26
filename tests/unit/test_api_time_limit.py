"""The total time of ``POST /ask`` and the number of questions answered at once (FR-4)."""

import asyncio
import json
import threading
import time
from collections.abc import Iterator, Sequence

import httpx2
import pytest
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from fake_retriever import FakeRetriever
from fastapi import FastAPI

from exegesis.api.app import create_app
from exegesis.api.logs import request_id_var
from exegesis.api.time_limit import AnswerLimits
from exegesis.generation.models import Passage
from exegesis.generation.ports import PassageSource
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService
from exegesis.retrieval.ports import RetrievedChunk, Retriever

CHUNK = RetrievedChunk(kanun_no=4857, sira=0, articles=((4857, "17"),), score=0.9)
GOOD = json.dumps(
    {"answer": "Cevap.", "citations": [{"kanun_no": 4857, "madde_no": "17"}], "no_source": False}
)
LIMITS = AnswerLimits()
SHORT = AnswerLimits(total_seconds=0.5, model_call_seconds=0.1)


class BlockingRetriever:
    """Holds every question until ``release`` is set."""

    def __init__(self) -> None:
        self.release = threading.Event()

    def retrieve(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        self.release.wait(timeout=20)
        return [CHUNK]


class RequestIdPassages:
    """Gives the request id the worker sees as the text of every passage."""

    def passages(self, chunks: Sequence[RetrievedChunk]) -> list[Passage]:
        text = str(request_id_var.get())
        return [Passage(chunk.kanun_no, chunk.articles, text) for chunk in chunks]


@pytest.fixture
def blocking() -> Iterator[BlockingRetriever]:
    retriever = BlockingRetriever()
    yield retriever
    retriever.release.set()  # a failed test must not leave threads waiting


def app(
    retriever: Retriever,
    llm: FakeLLMProvider,
    limits: AnswerLimits = LIMITS,
    passages: PassageSource | None = None,
) -> FastAPI:
    service = AnswerService(
        retriever=retriever,
        passages=passages or FakePassageSource({(4857, 0): "Madde 17 metni"}),
        llm=llm,
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )
    return create_app(service, limits=limits)


def connect(application: FastAPI) -> httpx2.AsyncClient:
    transport = httpx2.ASGITransport(app=application, raise_app_exceptions=False)
    return httpx2.AsyncClient(transport=transport, base_url="http://test")


async def ask(client: httpx2.AsyncClient) -> httpx2.Response:
    return await client.post("/ask", json={"question": "soru"}, headers={"X-Request-ID": "abc-1"})


def test_ask_answers_504_when_the_answer_takes_too_long(blocking: BlockingRetriever) -> None:
    async def scenario() -> httpx2.Response:
        async with connect(app(blocking, FakeLLMProvider([GOOD]), SHORT)) as client:
            started = time.monotonic()
            response = await ask(client)
            # The worker is still held: the client did not wait for it.
            assert time.monotonic() - started < 5
            return response

    response = asyncio.run(scenario())

    assert response.status_code == 504
    assert response.json() == {"error": "gateway_timeout", "request_id": "abc-1"}


def test_ask_answers_504_when_no_time_is_left_for_a_model_call() -> None:
    # Retrieval is instant, but there is never room for a whole model call.
    limits = AnswerLimits(total_seconds=5.0, model_call_seconds=6.0)

    async def scenario() -> httpx2.Response:
        application = app(FakeRetriever([CHUNK]), FakeLLMProvider([GOOD]), limits)
        async with connect(application) as client:
            return await ask(client)

    assert asyncio.run(scenario()).status_code == 504


def test_ask_answers_503_when_all_slots_are_busy(blocking: BlockingRetriever) -> None:
    async def scenario() -> tuple[httpx2.Response, int, list[int]]:
        llm = FakeLLMProvider([GOOD] * LIMITS.slots)
        async with connect(app(blocking, llm)) as client:
            running = [asyncio.create_task(ask(client)) for _ in range(LIMITS.slots)]
            await asyncio.sleep(0.2)  # let them take their slots
            refused = await ask(client)
            health = (await client.get("/health")).status_code
            blocking.release.set()
            return refused, health, [(await task).status_code for task in running]

    refused, health, finished = asyncio.run(scenario())

    assert refused.status_code == 503
    assert refused.json() == {"error": "service_unavailable", "request_id": "abc-1"}
    assert health == 200
    assert finished == [200] * LIMITS.slots


def test_slot_is_freed_only_when_the_worker_finishes(blocking: BlockingRetriever) -> None:
    async def scenario() -> tuple[list[int], int, int]:
        # One reply: a worker whose time is over must leave it to the last question.
        async with connect(app(blocking, FakeLLMProvider([GOOD]), SHORT)) as client:
            timed_out = await asyncio.gather(*(ask(client) for _ in range(LIMITS.slots)))
            busy = await ask(client)
            blocking.release.set()
            after = busy
            for _ in range(5):  # the rate limit allows ten questions in all
                await asyncio.sleep(0.1)
                after = await ask(client)
                if after.status_code != 503:
                    break
            return [r.status_code for r in timed_out], busy.status_code, after.status_code

    timed_out, busy, after = asyncio.run(scenario())

    assert timed_out == [504] * LIMITS.slots
    assert busy == 503
    assert after == 200


def test_the_worker_sees_the_request_id() -> None:
    async def scenario() -> httpx2.Response:
        application = app(
            FakeRetriever([CHUNK]), FakeLLMProvider([GOOD]), passages=RequestIdPassages()
        )
        async with connect(application) as client:
            return await ask(client)

    assert asyncio.run(scenario()).json()["citations"][0]["snippet"] == "abc-1"
