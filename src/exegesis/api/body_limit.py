"""Limits the size of a request body."""

from fastapi import HTTPException
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from exegesis.api.errors import PAYLOAD_TOO_LARGE, error_response

# The server cannot reuse a connection whose body was left unread.
_CLOSE = {"Connection": "close"}
# Larger than any limit, so a longer number is rejected without being converted.
_MAX_DIGITS = 10


class BodyLimitMiddleware:
    """Pure ASGI. Answers 413 for a body over ``max_bytes``.

    A Content-Length over the limit is refused before the body is read, on every path. The
    bytes actually received are counted too, so a body without Content-Length (chunked) or with
    a wrong one is cut off; that part applies only where something reads the body. A
    Content-Length that is not a number is left to the server.
    """

    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        if self._declared_too_large(Headers(scope=scope).get("content-length")):
            await error_response(413, PAYLOAD_TOO_LARGE, _CLOSE)(scope, receive, send)
            return

        received = 0

        async def counting_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    # FastAPI re-raises an HTTPException from the body read as it is; any other
                    # exception there becomes a 400.
                    raise HTTPException(413, headers=_CLOSE)
            return message

        await self.app(scope, counting_receive, send)

    def _declared_too_large(self, declared: str | None) -> bool:
        if declared is None or not (declared.isascii() and declared.isdigit()):
            return False
        digits = declared.lstrip("0")
        return len(digits) > _MAX_DIGITS or int(digits or "0") > self.max_bytes
