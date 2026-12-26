"""Bounds how long one question may take and how many are answered at once (FR-4).

A Python thread cannot be stopped from outside, so there are two limits: the client gets
its response after ``total_seconds``, and the worker starts no model call it has no time to
finish. A worker that is left behind keeps its slot until it really ends.
"""

import asyncio
import contextvars
import threading
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from typing import Protocol

from exegesis.generation.models import Answer
from exegesis.generation.service import AnswerTimeoutError


@dataclass(frozen=True, slots=True)
class AnswerLimits:
    """``model_call_seconds`` is the longest one model call is expected to take."""

    total_seconds: float = 30.0
    model_call_seconds: float = 20.0
    slots: int = 4


class QuestionAnswerer(Protocol):
    """``AnswerService``, or something that builds one for each question."""

    def answer(self, question: str, may_call_model: Callable[[], bool] | None = None) -> Answer: ...


class AnswerSlotsBusyError(RuntimeError):
    """Every slot is taken; the question was not started."""


class TimeLimitedAnswers:
    """Runs a ``QuestionAnswerer`` in worker threads within ``AnswerLimits``."""

    def __init__(
        self,
        service: QuestionAnswerer,
        limits: AnswerLimits,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._service = service
        self._limits = limits
        self._clock = clock
        self._executor = ThreadPoolExecutor(limits.slots, thread_name_prefix="answer")
        self._slots = threading.Semaphore(limits.slots)

    async def answer(self, question: str) -> Answer:
        """Raises ``AnswerSlotsBusyError`` or ``AnswerTimeoutError``, or what the service does."""
        if not self._slots.acquire(blocking=False):
            raise AnswerSlotsBusyError("every answer slot is busy")
        last_call_start = (
            self._clock() + self._limits.total_seconds - self._limits.model_call_seconds
        )

        def may_call_model() -> bool:
            return self._clock() <= last_call_start

        # The worker gets a copy of the context, the request id included.
        context = contextvars.copy_context()
        work = self._executor.submit(context.run, self._service.answer, question, may_call_model)
        # On the thread's own future: the asyncio one below is done as soon as it is cancelled.
        work.add_done_callback(self._free_slot)

        waiting = asyncio.wrap_future(work)
        done, _ = await asyncio.wait({waiting}, timeout=self._limits.total_seconds)
        if not done:
            # The thread goes on; cancelling only drops its late result or error.
            waiting.cancel()
            raise AnswerTimeoutError("the answer took longer than the time limit")
        return waiting.result()

    def _free_slot(self, _: Future[Answer]) -> None:
        self._slots.release()
