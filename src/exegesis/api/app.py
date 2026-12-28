"""FastAPI application factory."""

import time
from collections.abc import Callable
from importlib.metadata import version
from pathlib import Path
from typing import Literal, cast

from fastapi import FastAPI
from pydantic import BaseModel
from starlette.staticfiles import StaticFiles

from exegesis.api.body_limit import BodyLimitMiddleware
from exegesis.api.errors import install_error_handling
from exegesis.api.logs import request_id_var
from exegesis.api.rate_limit import RateLimitMiddleware, SlidingWindowLimiter
from exegesis.api.request_id import RequestIdMiddleware
from exegesis.api.schemas import AskRequest, AskResponse
from exegesis.api.security_headers import UI_PATH, SecurityHeadersMiddleware
from exegesis.api.time_limit import AnswerLimits, QuestionAnswerer, TimeLimitedAnswers

# POST /ask, per client address.
ASK_LIMIT = 10
ASK_WINDOW_SECONDS = 60.0
# Client addresses the limit remembers at once; a new one is refused while that many are held.
MAX_TRACKED_ADDRESSES = 10_000

# The widest legal body: 1000 characters, each escaped as a 12-byte surrogate pair, plus the
# envelope, is about 12 KB. Whitespace around the question is stripped before its length is
# checked, so padding up to this size is accepted too.
MAX_BODY_BYTES = 16 * 1024

# The single-page UI (FR-9), served under /ui/.
UI_DIRECTORY = Path(__file__).parent / "static"

DEFAULT_LIMITS = AnswerLimits()


class HealthResponse(BaseModel):
    status: Literal["ok"]


def create_app(
    answer_service: QuestionAnswerer | None = None,
    clock: Callable[[], float] = time.monotonic,
    limits: AnswerLimits = DEFAULT_LIMITS,
) -> FastAPI:
    """Build the application. A factory keeps tests free of import-time state.

    ``POST /ask`` and the UI under ``/ui/`` exist only when a service is given; only
    ``/ask`` is rate limited.
    """
    app = FastAPI(title="Exegesis", version=version("exegesis"))
    # Added first, so it is the innermost: inside the rate limit, which counts a request whose
    # body is too large, and inside the error handling, so a failure in it is a 500 with the id.
    app.add_middleware(BodyLimitMiddleware, max_bytes=MAX_BODY_BYTES)
    if answer_service is not None:
        limiter = SlidingWindowLimiter(ASK_LIMIT, ASK_WINDOW_SECONDS, clock, MAX_TRACKED_ADDRESSES)
        app.add_middleware(RateLimitMiddleware, limiter=limiter, path="/ask")
    install_error_handling(app)
    # Added after the error handling, so it wraps it: a 500 response gets the id too.
    app.add_middleware(RequestIdMiddleware)
    # Added after the request id, so it is the outermost: every response gets the headers.
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/health")
    def health() -> HealthResponse:
        return HealthResponse(status="ok")

    if answer_service is not None:
        _add_ask_route(app, TimeLimitedAnswers(answer_service, limits, clock))
        _add_ui(app)

    return app


def _add_ui(app: FastAPI) -> None:
    # A mount, not a middleware: routing hands /ui/... to the static files. A missing folder
    # (a package built without it) is a RuntimeError at start, not a 404 later.
    static_files = StaticFiles(directory=UI_DIRECTORY, html=True, check_dir=True)
    app.mount(UI_PATH, static_files, name="ui")


def _add_ask_route(app: FastAPI, answers: TimeLimitedAnswers) -> None:
    @app.post("/ask")
    async def ask(body: AskRequest) -> AskResponse:
        answer = await answers.answer(body.question)
        # RequestIdMiddleware has set it; pydantic would reject None.
        request_id = cast(str, request_id_var.get())
        return AskResponse.from_answer(answer, request_id)
