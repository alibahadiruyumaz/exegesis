"""Security headers: nosniff on every response, a CSP on the UI (acceptance 34, second layer)."""

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

# Where the UI is mounted (api/app.py mounts it here) and where the CSP applies.
UI_PATH = "/ui"

# The page loads its script, stylesheet, fonts and icon from its own origin and asks only its own
# origin: no inline code, no eval, no forms, no framing. The docs page is outside /ui and gets no
# CSP, because it loads its script from a CDN.
CONTENT_SECURITY_POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
    "font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)


class SecurityHeadersMiddleware:
    """Pure ASGI. Add it last, so it is the outermost: 413, 429 and 500 carry the headers too."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Behind a root path the server's path includes it; routing strips it, so do we.
        path = scope["path"].removeprefix(scope.get("root_path", ""))
        in_ui = path == UI_PATH or path.startswith(UI_PATH + "/")

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                # Assigned, not appended: a value the app already set is replaced.
                headers["X-Content-Type-Options"] = "nosniff"
                if in_ui:
                    headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
            await send(message)

        await self.app(scope, receive, send_with_headers)
