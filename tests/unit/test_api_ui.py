"""The UI is served from the API app, under /ui/, only when the app has a service."""

import asyncio
import json
from pathlib import Path
from typing import Any

import pytest
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from fake_retriever import FakeRetriever
from fastapi import FastAPI
from fastapi.testclient import TestClient

from exegesis.api.app import ASK_LIMIT, create_app
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService
from exegesis.retrieval.ports import RetrievedChunk

STATIC = Path(__file__).parents[2] / "src" / "exegesis" / "api" / "static"
# Stands for a request body: it has no shape the log masking would catch.
MARKER = "MARKER-7f3a"
CHUNK = RetrievedChunk(kanun_no=4857, sira=0, articles=((4857, "17"),), score=0.9)
FONTS = ("archivo-latin", "archivo-tr", "besley-latin", "besley-tr")
REPLY = json.dumps(
    {"answer": "Cevap.", "citations": [{"kanun_no": 4857, "madde_no": "17"}], "no_source": False}
)


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def build_app(clock: Clock | None = None) -> FastAPI:
    service = AnswerService(
        retriever=FakeRetriever([CHUNK]),
        passages=FakePassageSource({(4857, 0): "Madde 17 metni"}),
        llm=FakeLLMProvider([REPLY] * (ASK_LIMIT + 5)),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )
    return create_app(service, clock=clock or Clock())


def client() -> TestClient:
    return TestClient(build_app(), raise_server_exceptions=False)


def asgi_get(app: FastAPI, path: str) -> tuple[int, bytes]:
    """Calls the app with ``path`` as the server would set it: already percent-decoded.

    An HTTP client may tidy ``..`` away before the request leaves; this does not.
    """
    messages: list[dict[str, Any]] = []
    scope = {
        "type": "http",
        # Only the call that checks the 200 baseline needs this: from spec 2.4 on, a file
        # response skips its disconnect listener. The 404 path is not affected by it.
        "asgi": {"version": "3.0", "spec_version": "2.4"},
        "http_version": "1.1",
        "method": "GET",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [],
        "client": ("127.0.0.1", 50000),
        "server": ("testserver", 80),
    }

    async def receive() -> dict[str, Any]:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict[str, Any]) -> None:
        messages.append(message)

    asyncio.run(app(scope, receive, send))  # type: ignore[arg-type]
    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    return status, body


def test_an_app_without_a_service_has_no_ui_and_still_serves_health() -> None:
    bare = TestClient(create_app(), raise_server_exceptions=False)

    assert bare.get("/ui/").status_code == 404
    assert bare.get("/health").status_code == 200


def test_an_app_with_a_service_fails_to_start_when_the_static_folder_is_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setattr("exegesis.api.app.UI_DIRECTORY", tmp_path / "missing")

    with pytest.raises(RuntimeError):
        build_app()


def test_the_page_and_the_script_are_served() -> None:
    web = client()

    page = web.get("/ui/")
    assert page.status_code == 200
    assert "<title>Exegesis</title>" in page.text
    assert web.get("/ui/app.js").status_code == 200
    assert page.headers["x-request-id"]


def test_the_path_without_a_slash_redirects_to_the_one_with() -> None:
    response = client().get("/ui", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"].endswith("/ui/")


def test_a_missing_file_is_the_common_json_error_without_a_stack_trace() -> None:
    response = client().get("/ui/yok.js")

    assert response.status_code == 404
    body = response.json()
    assert set(body) == {"error", "request_id"}
    assert body["error"] == "not_found"
    assert body["request_id"] == response.headers["x-request-id"]
    assert "Traceback" not in response.text
    assert 'File "' not in response.text


@pytest.mark.parametrize(
    ("path", "types"),
    [
        ("/ui/", {"text/html"}),
        ("/ui/app.js", {"text/javascript", "application/javascript"}),
        ("/ui/style.css", {"text/css"}),
    ],
)
def test_each_file_is_served_with_its_own_content_type(path: str, types: set[str]) -> None:
    response = client().get(path)

    assert response.status_code == 200
    assert response.headers["content-type"].split(";")[0] in types


def test_a_post_to_the_page_is_a_405_json_error_that_does_not_repeat_the_body() -> None:
    response = client().post("/ui/", content=MARKER)

    assert response.status_code == 405
    assert response.json()["error"] == "method_not_allowed"
    assert MARKER not in response.text


def test_the_page_does_not_use_up_the_ask_quota() -> None:
    web = TestClient(build_app(Clock()), raise_server_exceptions=False)

    page_statuses = {web.get("/ui/").status_code for _ in range(ASK_LIMIT + 2)}
    asked = [web.post("/ask", json={"question": "soru"}).status_code for _ in range(ASK_LIMIT)]
    refused = web.post("/ask", json={"question": "soru"})

    assert page_statuses == {200}
    assert asked == [200] * ASK_LIMIT
    assert refused.status_code == 429


@pytest.mark.parametrize(
    ("path", "marker"),
    [
        # One level up is the api folder; four levels up is the repository root.
        ("/ui/../app.py", b"create_app"),
        ("/ui/../../../../pyproject.toml", b"[project]"),
    ],
)
def test_a_path_that_climbs_out_of_the_folder_is_a_404(path: str, marker: bytes) -> None:
    # The target must exist and hold the marker, or a 404 would prove nothing.
    target = (STATIC / path.removeprefix("/ui/")).resolve()
    assert target.is_file()
    assert marker in target.read_bytes()

    status, body = asgi_get(build_app(), path)

    assert status == 404
    assert marker not in body


def test_dot_dot_is_resolved_but_not_beyond_the_folder() -> None:
    app = build_app()

    # The same app serves a real file, also through a ".." that stays inside the folder.
    assert asgi_get(app, "/ui/app.js")[0] == 200
    assert asgi_get(app, "/ui/../static/app.js")[0] == 200


@pytest.mark.parametrize("name", ["icon.svg", *(f"fonts/{font}.woff2" for font in FONTS)])
def test_the_icon_and_the_fonts_are_served(name: str) -> None:
    response = client().get(f"/ui/{name}")

    assert response.status_code == 200
    assert response.content == (STATIC / name).read_bytes()


def test_the_static_folder_holds_only_the_ui_files() -> None:
    files = (item for item in STATIC.rglob("*") if item.is_file())

    assert sorted(item.relative_to(STATIC).as_posix() for item in files) == [
        "app.js",
        "fonts/OFL-archivo.txt",
        "fonts/OFL-besley.txt",
        *(f"fonts/{font}.woff2" for font in FONTS),
        "icon.svg",
        "index.html",
        "style.css",
    ]
