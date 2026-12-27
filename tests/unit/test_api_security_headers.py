"""Every response says "do not sniff"; the UI also gets a CSP (acceptance 34, second layer)."""

import asyncio
import json
from collections.abc import Callable
from typing import Any

import pytest
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from fake_retriever import FakeRetriever
from fastapi import FastAPI
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.testclient import TestClient
from starlette.routing import Mount

from exegesis.api.app import ASK_LIMIT, MAX_BODY_BYTES, create_app
from exegesis.api.security_headers import SecurityHeadersMiddleware
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService
from exegesis.retrieval.ports import RetrievedChunk

NOSNIFF = "x-content-type-options"
CSP = "content-security-policy"
EXPECTED_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
    "font-src 'self'; img-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
)
CHUNK = RetrievedChunk(kanun_no=4857, sira=0, articles=((4857, "17"),), score=0.9)
REPLY = json.dumps(
    {"answer": "Cevap.", "citations": [{"kanun_no": 4857, "madde_no": "17"}], "no_source": False}
)
QUESTION = {"question": "soru"}
JSON = {"Content-Type": "application/json"}


class Clock:
    def __call__(self) -> float:
        return 1000.0


def build_app() -> FastAPI:
    service = AnswerService(
        retriever=FakeRetriever([CHUNK]),
        passages=FakePassageSource({(4857, 0): "Madde 17 metni"}),
        llm=FakeLLMProvider([REPLY] * (ASK_LIMIT + 5)),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )
    app = create_app(service, clock=Clock())

    @app.get("/boom")
    def boom() -> None:
        raise ValueError("MARKER-7f3a")

    @app.get("/preset")
    def preset() -> JSONResponse:
        # A value other than ours, so that keeping it would show.
        return JSONResponse({}, headers={"X-Content-Type-Options": "sniff-me"})

    return app


def client() -> TestClient:
    return TestClient(build_app(), raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/health"),
        ("GET", "/ui/"),
        ("GET", "/ui/yok.js"),
        ("POST", "/ask"),
        ("GET", "/docs"),
        ("GET", "/openapi.json"),
    ],
)
def test_every_response_carries_nosniff(method: str, path: str) -> None:
    kwargs: dict[str, Any] = {"json": QUESTION} if path == "/ask" else {}

    response = client().request(method, path, **kwargs)

    assert response.headers[NOSNIFF] == "nosniff"


# Each error is made in a different layer, so each is its own case: one that fails alone
# shows which layer sends a response without the header.
ERRORS: list[Any] = [
    pytest.param(
        lambda web: web.post("/ask", content=b"x" * (MAX_BODY_BYTES + 1), headers=JSON),
        413,
        id="413-body-limit",
    ),
    pytest.param(lambda web: web.post("/ask", json={"question": ""}), 422, id="422-validation"),
    pytest.param(lambda web: web.post("/ui/", content="x"), 405, id="405-static-files"),
    pytest.param(lambda web: web.get("/boom"), 500, id="500-unhandled"),
]


@pytest.mark.parametrize(("send", "status"), ERRORS)
def test_an_error_made_deep_inside_the_stack_carries_nosniff_too(
    send: Callable[[TestClient], Any], status: int
) -> None:
    response = send(client())

    assert response.status_code == status
    assert response.headers[NOSNIFF] == "nosniff"
    assert response.headers["x-request-id"]


def test_the_rate_limit_answer_carries_nosniff() -> None:
    web = client()
    for _ in range(ASK_LIMIT):
        web.post("/ask", json=QUESTION)

    response = web.post("/ask", json=QUESTION)

    assert response.status_code == 429
    assert response.headers[NOSNIFF] == "nosniff"


@pytest.mark.parametrize(
    "path",
    [
        "/ui/",
        "/ui/app.js",
        "/ui/style.css",
        "/ui/icon.svg",
        "/ui/fonts/besley-tr.woff2",
        "/ui/yok.js",
        "/ui",
    ],
)
def test_the_ui_gets_the_csp(path: str) -> None:
    response = client().get(path, follow_redirects=False)

    assert response.headers[CSP] == EXPECTED_CSP


def test_the_csp_allows_no_inline_code_and_no_eval() -> None:
    value = client().get("/ui/").headers[CSP]

    assert "unsafe-inline" not in value
    assert "unsafe-eval" not in value
    assert "script-src 'self'" in value


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/health"),
        ("POST", "/ask"),
        ("GET", "/docs"),
        ("GET", "/openapi.json"),
        ("GET", "/uix"),
        ("GET", "/ui-old/"),
    ],
)
def test_nothing_outside_the_ui_gets_the_csp(method: str, path: str) -> None:
    kwargs: dict[str, Any] = {"json": QUESTION} if path == "/ask" else {}

    response = client().request(method, path, **kwargs)

    assert CSP not in response.headers


def test_each_header_is_sent_once() -> None:
    web = client()

    for response in (web.get("/ui/"), web.get("/boom")):
        assert response.headers.get_list(NOSNIFF) == ["nosniff"]
    assert web.get("/ui/").headers.get_list(CSP) == [EXPECTED_CSP]


def test_a_header_the_app_already_set_is_replaced_not_repeated() -> None:
    response = client().get("/preset")

    assert response.headers.get_list(NOSNIFF) == ["nosniff"]


def test_a_preset_csp_under_the_ui_is_replaced_not_kept() -> None:
    # Wrapped directly: the /ui mount shadows any route added after it.
    app = SecurityHeadersMiddleware(
        PlainTextResponse("x", headers={"Content-Security-Policy": "default-src *"})
    )

    response = TestClient(app).get("/ui/x")

    assert response.headers.get_list(CSP) == [EXPECTED_CSP]


def test_behind_a_root_path_the_ui_still_gets_the_csp_and_the_rest_does_not() -> None:
    # The server puts the root path into scope["path"] too: "/api/ui/" with root_path "/api".
    web = TestClient(build_app(), root_path="/api", raise_server_exceptions=False)

    ui = web.get("/api/ui/")
    health = web.get("/api/health")

    assert ui.status_code == 200
    assert ui.headers[CSP] == EXPECTED_CSP
    assert health.status_code == 200
    assert CSP not in health.headers
    assert health.headers[NOSNIFF] == "nosniff"


def test_the_csp_path_is_the_path_the_ui_is_mounted_on() -> None:
    from exegesis.api.security_headers import UI_PATH

    mounts = [route.path for route in build_app().routes if isinstance(route, Mount)]

    assert mounts == [UI_PATH]


def test_a_scope_that_is_not_http_passes_through_untouched() -> None:
    from exegesis.api.security_headers import SecurityHeadersMiddleware

    seen: list[tuple[Any, Any, Any]] = []

    async def inner(scope: Any, receive: Any, send: Any) -> None:
        seen.append((scope, receive, send))

    async def receive() -> dict[str, str]:
        return {"type": "lifespan.startup"}

    async def send(message: dict[str, Any]) -> None:
        raise AssertionError("the middleware must not send anything on its own")

    scope = {"type": "lifespan"}

    asyncio.run(SecurityHeadersMiddleware(inner)(scope, receive, send))  # type: ignore[arg-type]

    assert len(seen) == 1
    assert seen[0][0] is scope
    assert seen[0][1] is receive
    assert seen[0][2] is send
