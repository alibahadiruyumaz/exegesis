"""The Claude adapter, with the SDK's HTTP transport faked. Nothing here reaches the network."""

import io
import json
import logging
import ssl
import traceback
from collections.abc import Callable, Iterator
from typing import Any

import httpx2
import pytest
from fake_passage_source import FakePassageSource
from fake_retriever import FakeRetriever
from fastapi.testclient import TestClient

from exegesis.api.app import create_app
from exegesis.api.logs import configure_logging
from exegesis.generation.parse import REPLY_SCHEMA
from exegesis.generation.ports import LLMError, LLMRequest, Usage
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService
from exegesis.infrastructure.anthropic_llm import (
    API_KEY_VARIABLE,
    EVAL_MAX_RETRIES,
    AnthropicLLM,
)
from exegesis.retrieval.ports import RetrievedChunk

# Deliberately without the "sk-" shape, so that log masking cannot hide a leak.
KEY = "KEY-MARKER-91c4"
PROMPT = "PROMPT-MARKER-5d2e"
REQUEST = LLMRequest(system="system text", user=PROMPT)
REPLY = '{"answer": "Cevap.", "citations": [], "no_source": true}'

Handler = Callable[[httpx2.Request], httpx2.Response]


def message(stop_reason: str = "end_turn", text: str = REPLY) -> httpx2.Response:
    body: dict[str, Any] = {
        "id": "msg_1",
        "type": "message",
        "role": "assistant",
        "model": "claude-haiku-5-5",
        "content": [
            {"type": "thinking", "thinking": "", "signature": "s"},
            {"type": "text", "text": text},
        ],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 120, "output_tokens": 30},
    }
    return httpx2.Response(200, json=body, headers={"request-id": "req_ok_1"})


def failure(status: int, headers: dict[str, str] | None = None) -> httpx2.Response:
    body = {"type": "error", "error": {"type": "api_error", "message": f"bad {KEY} {PROMPT}"}}
    return httpx2.Response(
        status,
        json=body,
        headers={"request-id": "req_bad_1", "retry-after-ms": "1", **(headers or {})},
    )


class Server:
    """Answers every request with ``handler`` and keeps what was sent."""

    def __init__(self, handler: Handler) -> None:
        self.requests: list[httpx2.Request] = []
        self._handler = handler
        self.transport = httpx2.MockTransport(self._handle)

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        return self._handler(request)


def adapter(server: Server, usages: list[Usage] | None = None) -> AnthropicLLM:
    on_usage = None if usages is None else usages.append
    return AnthropicLLM(KEY, on_usage=on_usage, transport=server.transport)


@pytest.fixture(autouse=True)
def no_custom_headers(monkeypatch: pytest.MonkeyPatch) -> None:
    # A value of the machine running the tests must not reach a request or a failure message.
    monkeypatch.delenv("ANTHROPIC_CUSTOM_HEADERS", raising=False)


@pytest.fixture(autouse=True)
def restore_logging() -> Iterator[None]:
    names = ("", "anthropic", "uvicorn", "uvicorn.error", "uvicorn.access")
    loggers = [logging.getLogger(name) for name in names]
    saved = [(list(item.handlers), item.level, item.propagate) for item in loggers]
    yield
    logging.captureWarnings(False)
    for item, (handlers, level, propagate) in zip(loggers, saved, strict=True):
        item.handlers = handlers
        item.setLevel(level)
        item.propagate = propagate


def test_returns_the_text_of_the_reply_and_skips_thinking_blocks() -> None:
    assert adapter(Server(lambda _: message())).complete(REQUEST) == REPLY


def test_sends_the_fixed_settings_to_the_messages_endpoint() -> None:
    server = Server(lambda _: message())

    adapter(server).complete(REQUEST)

    sent = server.requests[0]
    assert str(sent.url) == "https://api.anthropic.com/v1/messages"
    assert sent.headers["authorization"] == f"Bearer {KEY}"
    assert json.loads(sent.content) == {
        "model": "claude-haiku-5-5",
        "max_tokens": 4096,
        "system": "system text",
        "messages": [{"role": "user", "content": PROMPT}],
        "thinking": {"type": "adaptive"},
        "output_config": {
            "effort": "low",
            "format": {"type": "json_schema", "schema": REPLY_SCHEMA},
        },
    }
    assert sent.extensions["timeout"] == {"connect": 5.0, "read": 30.0, "write": 30.0, "pool": 30.0}


def test_reports_the_tokens_of_each_reply() -> None:
    usages: list[Usage] = []

    adapter(Server(lambda _: message()), usages).complete(REQUEST)

    assert usages == [Usage(input_tokens=120, output_tokens=30)]


@pytest.mark.parametrize("status", [400, 401, 429, 500])
def test_raises_llm_error_after_one_attempt_by_default(status: int) -> None:
    server = Server(lambda _: failure(status))

    with pytest.raises(LLMError, match=f"status={status}, request_id=req_bad_1"):
        adapter(server).complete(REQUEST)

    assert len(server.requests) == 1


@pytest.mark.parametrize(("status", "attempts"), [(400, 1), (429, 3), (500, 3)])
def test_retries_only_transient_failures_with_the_eval_setting(status: int, attempts: int) -> None:
    server = Server(lambda _: failure(status))
    llm = AnthropicLLM.from_environment(
        {API_KEY_VARIABLE: KEY}, transport=server.transport, max_retries=EVAL_MAX_RETRIES
    )

    with pytest.raises(LLMError):
        llm.complete(REQUEST)

    assert len(server.requests) == attempts


def test_raises_llm_error_when_the_provider_times_out() -> None:
    def time_out(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("slow", request=request)

    with pytest.raises(LLMError, match="APITimeoutError, status=none, request_id=none"):
        adapter(Server(time_out)).complete(REQUEST)


@pytest.mark.parametrize("stop_reason", ["refusal", "max_tokens"])
def test_raises_llm_error_for_a_reply_that_did_not_finish(stop_reason: str) -> None:
    usages: list[Usage] = []
    server = Server(lambda _: message(stop_reason=stop_reason))

    with pytest.raises(LLMError, match=f"{stop_reason}, status=200, request_id=req_ok_1"):
        adapter(server, usages).complete(REQUEST)

    assert len(usages) == 1  # a reply that is thrown away is still billed


def test_raises_llm_error_for_a_reply_without_text() -> None:
    with pytest.raises(LLMError, match="empty_reply"):
        adapter(Server(lambda _: message(text=""))).complete(REQUEST)


def test_raises_llm_error_when_a_success_status_carries_no_message() -> None:
    server = Server(lambda _: httpx2.Response(200, text="<html>proxy page</html>"))

    with pytest.raises(LLMError):
        adapter(server).complete(REQUEST)


def test_does_not_follow_a_redirect_with_the_key() -> None:
    elsewhere = {"location": "https://elsewhere.example/v1/messages"}
    server = Server(lambda _: httpx2.Response(307, headers=elsewhere))

    with pytest.raises(LLMError, match="status=307"):
        adapter(server).complete(REQUEST)

    assert [request.url.host for request in server.requests] == ["api.anthropic.com"]


def test_logs_type_status_and_request_id_but_no_key_or_prompt() -> None:
    output = io.StringIO()
    configure_logging(output)

    with pytest.raises(LLMError) as raised:
        adapter(Server(lambda _: failure(401))).complete(REQUEST)

    logged = output.getvalue()
    assert "type=AuthenticationError status=401 provider_request_id=req_bad_1" in logged
    everything = logged + "".join(traceback.format_exception(raised.value))
    assert KEY not in everything
    assert PROMPT not in everything


def test_keeps_the_prompt_out_of_the_log_when_the_sdk_is_set_to_debug() -> None:
    output = io.StringIO()
    configure_logging(output)
    logging.getLogger("anthropic").setLevel(logging.DEBUG)  # what ANTHROPIC_LOG=debug does
    logging.getLogger().setLevel(logging.DEBUG)

    adapter(Server(lambda _: message())).complete(REQUEST)

    assert PROMPT not in output.getvalue()


def test_ask_answers_503_when_the_provider_fails() -> None:
    chunk = RetrievedChunk(kanun_no=4857, sira=0, articles=((4857, "17"),), score=0.9)
    service = AnswerService(
        retriever=FakeRetriever([chunk]),
        passages=FakePassageSource({(4857, 0): "Madde 17 metni"}),
        llm=adapter(Server(lambda _: failure(500))),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )
    output = io.StringIO()
    client = TestClient(create_app(service), raise_server_exceptions=False)
    configure_logging(output)

    response = client.post("/ask", json={"question": PROMPT}, headers={"X-Request-ID": "abc-503"})

    assert response.status_code == 503
    assert response.json() == {"error": "service_unavailable", "request_id": "abc-503"}
    assert "provider_request_id=req_bad_1" in output.getvalue()
    assert KEY not in output.getvalue() + response.text
    assert PROMPT not in output.getvalue() + response.text


def test_ignores_anthropic_variables_that_would_redirect_or_reauthenticate(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("ANTHROPIC_BASE_URL", "https://elsewhere.example")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "OTHER-KEY")
    monkeypatch.setenv("ANTHROPIC_AUTH_TOKEN", "OTHER-TOKEN")
    server = Server(lambda _: message())

    adapter(server).complete(REQUEST)

    sent = server.requests[0]
    assert sent.url.host == "api.anthropic.com"
    assert sent.headers["authorization"] == f"Bearer {KEY}"
    assert "x-api-key" not in sent.headers


@pytest.mark.parametrize(
    "header",
    ["Authorization: Bearer OTHER", "authorization: Bearer OTHER", "X-Api-Key: OTHER"],
)
def test_sends_only_the_project_key_when_custom_headers_carry_another_one(
    header: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_CUSTOM_HEADERS", header)
    server = Server(lambda _: message())

    adapter(server).complete(REQUEST)

    sent = server.requests[0]
    assert sent.headers.get_list("authorization") == [f"Bearer {KEY}"]
    assert sent.headers.get_list("x-api-key") == []


def test_keeps_an_unrelated_custom_header(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_CUSTOM_HEADERS", "X-Unrelated: value")
    server = Server(lambda _: message())

    adapter(server).complete(REQUEST)

    sent = server.requests[0]
    assert sent.headers["x-unrelated"] == "value"
    assert sent.headers.get_list("authorization") == [f"Bearer {KEY}"]


def test_takes_the_key_from_its_own_variable() -> None:
    server = Server(lambda _: message())

    AnthropicLLM.from_environment({API_KEY_VARIABLE: KEY}, transport=server.transport).complete(
        REQUEST
    )

    assert server.requests[0].headers["authorization"] == f"Bearer {KEY}"


@pytest.mark.parametrize("environment", [{}, {API_KEY_VARIABLE: "  "}])
def test_does_not_start_without_its_own_key(
    environment: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "OTHER-KEY")

    with pytest.raises(LLMError, match=API_KEY_VARIABLE):
        AnthropicLLM.from_environment(environment)


def test_verifies_certificates_and_requires_tls_1_2() -> None:
    # No public way to read this back, so the test reaches into the clients.
    context = AnthropicLLM(KEY)._client._client._transport._pool._ssl_context  # type: ignore[attr-defined]

    assert context.verify_mode is ssl.CERT_REQUIRED
    assert context.check_hostname is True
    assert context.minimum_version is ssl.TLSVersion.TLSv1_2


@pytest.mark.parametrize(
    ("response", "kind"),
    [(message("refusal"), "refusal"), (message("max_tokens"), "max_tokens")],
)
def test_error_says_which_way_the_reply_ended(response: httpx2.Response, kind: str) -> None:
    with pytest.raises(LLMError) as raised:
        adapter(Server(lambda _: response)).complete(REQUEST)

    assert raised.value.kind == kind
