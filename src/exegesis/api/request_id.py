"""Gives every HTTP request an id, returned in the response and written on its log lines."""

import re
import uuid

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from exegesis.api.logs import request_id_var
from exegesis.masking import mask

HEADER = "X-Request-ID"
_ACCEPTED = re.compile(r"[A-Za-z0-9-]{1,64}")


class RequestIdMiddleware:
    """Pure ASGI: the context variable set here is visible to everything the request calls."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        incoming = Headers(scope=scope).get(HEADER, "")
        # A client's value goes into the logs, so only a short, plain one that mask() leaves
        # alone is kept.
        keep = _ACCEPTED.fullmatch(incoming) and mask(incoming) == incoming
        request_id = incoming if keep else str(uuid.uuid4())

        async def send_with_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message)[HEADER] = request_id
            await send(message)

        token = request_id_var.set(request_id)
        try:
            await self.app(scope, receive, send_with_id)
        finally:
            request_id_var.reset(token)
