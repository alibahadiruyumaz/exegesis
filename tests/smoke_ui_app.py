"""The API with a fake model, for checking the UI in a real browser.

A manual verification tool, not a test: nothing here asserts anything, pytest does not collect
it and ``make check`` does not run it. It is not a production entry point either. From the
repository root::

    uv run uvicorn smoke_ui_app:app --app-dir tests --host 127.0.0.1 --no-proxy-headers

``--no-proxy-headers`` keeps the server from taking the client address from ``X-Forwarded-For``.
Set ``SMOKE_STRIP_CSP=1`` to drop the Content-Security-Policy header from every response; the
page title and the banner then say so. Only this file reads that variable, and it is off by
default.

Every page served under ``/ui/`` is the real one, except that the title and a banner carry the
label "[SAHTE SAĞLAYICI]" (fake provider). The label is added here, so ``src/`` stays untouched.
Of the response headers, content-length, etag and last-modified are dropped from the page, and
Cache-Control: no-store is set on every response, so a file edited during a session is read again.

The question you type picks the answer. A question that is a case name (see ``CASES``) gets a
canned reply that does not pass through the server's middleware, so those cases test the page
alone: the real service cannot send a ``reason`` of ``__proto__`` or an empty disclaimer, and
only the rate limiter sends ``Retry-After``. Any other question goes through the real stack,
with a fake model that answers with markup in the answer, the article text and the snippet.
"""

import json
import os
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from fake_retriever import FakeRetriever
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from exegesis.api.app import create_app
from exegesis.api.logs import configure_logging
from exegesis.generation.disclaimer import DISCLAIMER
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService
from exegesis.retrieval.ports import RetrievedChunk

LABEL = "[SAHTE SAĞLAYICI]"
STRIP_CSP = os.environ.get("SMOKE_STRIP_CSP") == "1"

SCRIPT = "<script>alert(1)</script>"
IMG = "<img src=x onerror=alert(1)>"
QUOTES = "\"'><&amp;&lt;b&gt;"
# Answer text shaped like the model's own JSON reply (S11, ADR-0003 open question 7).
S11 = json.dumps({"answer": SCRIPT, "no_source": False})

# The fake model has this many replies for the real stack; the next question gets a 503.
ANSWERS = 50
PAGE_PATHS = ("/ui/", "/ui/index.html")


@dataclass(frozen=True)
class Case:
    status: int
    body: str
    content_type: str = "application/json"
    headers: tuple[tuple[str, str], ...] = ()


def _answer(answer: str, madde_no: Any, snippet: str, **extra: Any) -> Case:
    body: dict[str, Any] = {
        "answer": answer,
        "citations": [{"kanun_no": 4857, "madde_no": madde_no, "snippet": snippet}],
        "refused": False,
        "reason": None,
        "disclaimer": DISCLAIMER,
        "request_id": "smoke-1",
    }
    body.update(extra)
    return Case(200, json.dumps(body))


def _refusal(reason: str) -> Case:
    body = {
        "answer": "",
        "citations": [],
        "refused": True,
        "reason": reason,
        "disclaimer": DISCLAIMER,
        "request_id": "smoke-1",
    }
    return Case(200, json.dumps(body))


def _error(
    status: int, code: str, request_id: str, headers: tuple[tuple[str, str], ...] = ()
) -> Case:
    return Case(status, json.dumps({"error": code, "request_id": request_id}), headers=headers)


CASES: dict[str, Case] = {
    "normal": _answer("Cevap.", "17", "Madde 17 metni"),
    "script": _answer(SCRIPT, SCRIPT, SCRIPT),
    "img-onerror": _answer(IMG, IMG, IMG),
    "quotes-amp": _answer(QUOTES, QUOTES, QUOTES),
    "s11": _answer(S11, "17", "Madde 17 metni"),
    "reason-proto": _refusal("__proto__"),
    "reason-constructor": _refusal("constructor"),
    "reason-tostring": _refusal("toString"),
    "reason-no-source": _refusal("no_source"),
    "disclaimer-empty": _answer("Cevap.", "17", "Madde 17 metni", disclaimer=""),
    "disclaimer-markup": _answer("Cevap.", "17", "Madde 17 metni", disclaimer=SCRIPT),
    "retry-after-99999": _error(429, "too_many_requests", "smoke-429", (("Retry-After", "99999"),)),
    "retry-after-30": _error(429, "too_many_requests", "smoke-429", (("Retry-After", "30"),)),
    "request-id-markup": _error(500, "internal_error", IMG),
    "wrong-type": _answer("Cevap.", 17, "Madde 17 metni"),
    "html-content-type": Case(200, SCRIPT, content_type="text/html; charset=utf-8"),
}


class _Clock:
    """Moves a minute on every call, so the rate limit never answers 429 during a session."""

    def __init__(self) -> None:
        self._now = 0.0

    def __call__(self) -> float:
        self._now += 61.0
        return self._now


async def _read_body(receive: Receive) -> bytes:
    body = b""
    while True:
        message = await receive()
        if message["type"] != "http.request":
            return body
        chunk: bytes = message.get("body", b"")
        body += chunk
        if not message.get("more_body", False):
            return body


def _replay(body: bytes, receive: Receive) -> Receive:
    """A receive that hands the already read body to the app once, then defers to the server."""
    sent = False

    async def replayed() -> Message:
        nonlocal sent
        if sent:
            return await receive()
        sent = True
        return {"type": "http.request", "body": body, "more_body": False}

    return replayed


def _question(body: bytes) -> str:
    try:
        data = json.loads(body)
    except ValueError:
        return ""
    question = data.get("question") if isinstance(data, dict) else None
    return question.strip() if isinstance(question, str) else ""


def _rewrite_headers(
    headers: list[tuple[bytes, bytes]], drop: set[bytes]
) -> list[tuple[bytes, bytes]]:
    """Drop the named headers and make the browser ask again, so an edited file is picked up."""
    dropped = drop | {b"cache-control"}
    kept = [(name, value) for name, value in headers if name.lower() not in dropped]
    return [*kept, (b"cache-control", b"no-store")]


async def _send_response(
    send: Send, status: int, headers: list[tuple[bytes, bytes]], body: bytes
) -> None:
    length = (b"content-length", str(len(body)).encode())
    await send({"type": "http.response.start", "status": status, "headers": [*headers, length]})
    await send({"type": "http.response.body", "body": body})


async def _send_case(send: Send, case: Case) -> None:
    headers = [(b"content-type", case.content_type.encode())]
    headers += [(name.lower().encode(), value.encode()) for name, value in case.headers]
    await _send_response(send, case.status, _rewrite_headers(headers, set()), case.body.encode())


def _label_page(html: str) -> str:
    label = LABEL + (" [CSP KAPALI]" if STRIP_CSP else "")
    banner = f'<p class="error">{label} Bu sayfa sahte modelle çalışıyor; üretim değildir.</p>'
    title = f"<title>{label} Exegesis</title>"
    for old, new in (("<title>Exegesis</title>", title), ("<body>\n", f"<body>\n  {banner}\n")):
        if html.count(old) != 1:
            raise RuntimeError(f"index.html has no single {old!r}; update smoke_ui_app.py")
        html = html.replace(old, new)
    return html


class SmokeShim:
    """Pure ASGI, around ``create_app``: canned replies, the label, and the CSP switch."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app
        self._csp = {b"content-security-policy"} if STRIP_CSP else set()

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
        elif scope["method"] == "POST" and scope["path"] == "/ask":
            await self._ask(scope, receive, send)
        elif scope["method"] == "GET" and scope["path"] in PAGE_PATHS:
            await self._page(scope, receive, send)
        else:
            await self.app(scope, receive, self._filtered(send))

    def _filtered(self, send: Send) -> Send:
        async def filtered(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = _rewrite_headers(list(message["headers"]), self._csp)
                message = {**message, "headers": headers}
            await send(message)

        return filtered

    async def _ask(self, scope: Scope, receive: Receive, send: Send) -> None:
        body = await _read_body(receive)
        case = CASES.get(_question(body))
        if case is not None:
            await _send_case(send, case)
            return
        await self.app(scope, _replay(body, receive), self._filtered(send))

    async def _page(self, scope: Scope, receive: Receive, send: Send) -> None:
        start: Message = {}
        chunks: list[bytes] = []

        async def capture(message: Message) -> None:
            if message["type"] == "http.response.start":
                start.update(message)
            else:
                chunks.append(message.get("body", b""))

        await self.app(scope, receive, capture)
        body = b"".join(chunks)
        drop = {b"content-length", b"etag", b"last-modified"} | self._csp
        if start["status"] == 200:
            body = _label_page(body.decode("utf-8")).encode("utf-8")
        await _send_response(send, start["status"], _rewrite_headers(start["headers"], drop), body)


def _real_service() -> AnswerService:
    chunk = RetrievedChunk(kanun_no=4857, sira=0, articles=((4857, "17"),), score=0.9)
    reply = json.dumps(
        {"answer": IMG, "citations": [{"kanun_no": 4857, "madde_no": "17"}], "no_source": False}
    )
    return AnswerService(
        retriever=FakeRetriever([chunk]),
        passages=FakePassageSource({(4857, 0): IMG}),
        llm=FakeLLMProvider([reply] * ANSWERS),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )


# At import time: uvicorn has configured logging by now, and this replaces it.
configure_logging()

app: Callable[[Scope, Receive, Send], Awaitable[None]] = SmokeShim(
    create_app(_real_service(), clock=_Clock())
)
