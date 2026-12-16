"""FastAPI application factory."""

from typing import Literal, cast

from fastapi import FastAPI
from pydantic import BaseModel

from exegesis.api.errors import install_error_handling
from exegesis.api.logs import request_id_var
from exegesis.api.request_id import RequestIdMiddleware
from exegesis.api.schemas import AskRequest, AskResponse
from exegesis.generation.service import AnswerService


class HealthResponse(BaseModel):
    status: Literal["ok"]


def create_app(answer_service: AnswerService | None = None) -> FastAPI:
    """Build the application. A factory keeps tests free of import-time state.

    ``POST /ask`` exists only when a service is given.
    """
    app = FastAPI(title="Exegesis")
    install_error_handling(app)
    # Added last, so it wraps the error handling: a 500 response gets the id too.
    app.add_middleware(RequestIdMiddleware)

    @app.get("/health")
    def health() -> HealthResponse:
        return HealthResponse(status="ok")

    if answer_service is not None:
        _add_ask_route(app, answer_service)

    return app


def _add_ask_route(app: FastAPI, answer_service: AnswerService) -> None:
    # A plain def: FastAPI runs it in a worker thread, so a slow model call does not block
    # the event loop. The thread gets a copy of the context, the request id included.
    @app.post("/ask")
    def ask(body: AskRequest) -> AskResponse:
        answer = answer_service.answer(body.question)
        # RequestIdMiddleware has set it; pydantic would reject None.
        request_id = cast(str, request_id_var.get())
        return AskResponse.from_answer(answer, request_id)
