"""Turns every failure into {"error", "request_id"}, without input or exception messages."""

import logging
from collections.abc import Mapping
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from exegesis.api.logs import request_id_var
from exegesis.api.time_limit import AnswerSlotsBusyError
from exegesis.generation.ports import LLMError
from exegesis.generation.service import AnswerTimeoutError
from exegesis.ingestion.ports import EmbeddingError, StorageError
from exegesis.retrieval.ports import RetrievalError

logger = logging.getLogger(__name__)

PAYLOAD_TOO_LARGE = "payload_too_large"
# The phrase of 413 differs between Python versions, so its code is fixed here.
_FIXED_CODES = {413: PAYLOAD_TOO_LARGE}


def error_response(
    status: int, error: str, headers: Mapping[str, str] | None = None
) -> JSONResponse:
    body = {"error": error, "request_id": request_id_var.get()}
    return JSONResponse(body, status_code=status, headers=headers)


async def _unavailable(request: Request, error: Exception) -> JSONResponse:
    logger.error("a dependency is unavailable", exc_info=error)
    return error_response(503, "service_unavailable")


async def _timed_out(request: Request, error: Exception) -> JSONResponse:
    logger.error("the answer took too long", exc_info=error)
    return error_response(504, "gateway_timeout")


async def _invalid_request(request: Request, error: Exception) -> JSONResponse:
    # FastAPI's own 422 repeats the input back to the client.
    return error_response(422, "invalid_request")


async def _http_error(request: Request, error: HTTPException) -> JSONResponse:
    code = _FIXED_CODES.get(error.status_code) or (
        HTTPStatus(error.status_code).phrase.lower().replace(" ", "_")
    )
    return error_response(error.status_code, code, error.headers)


class UnhandledErrorMiddleware:
    """Answers 500 itself, while the request id is still set.

    A handler for ``Exception`` would run in Starlette's outermost middleware, after the id
    is gone, and the exception would go on to the server's log.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        response_started = False

        async def tracking_send(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, receive, tracking_send)
        except Exception as error:
            # A second response cannot be sent; the server has to drop the connection.
            if response_started:
                raise
            logger.error("unhandled error", exc_info=error)
            await error_response(500, "internal_error")(scope, receive, send)


def install_error_handling(app: FastAPI) -> None:
    """Register the handlers. Call it before adding the request id middleware."""
    unavailable = (LLMError, RetrievalError, StorageError, EmbeddingError, AnswerSlotsBusyError)
    for error_type in unavailable:
        app.add_exception_handler(error_type, _unavailable)
    app.add_exception_handler(AnswerTimeoutError, _timed_out)
    app.add_exception_handler(RequestValidationError, _invalid_request)
    app.add_exception_handler(HTTPException, _http_error)  # type: ignore[arg-type]
    app.add_middleware(UnhandledErrorMiddleware)
