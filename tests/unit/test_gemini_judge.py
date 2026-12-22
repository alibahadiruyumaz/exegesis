"""The Gemini judge adapter, with the HTTP transport faked. Nothing here reaches the network."""

import io
import json
import logging
import ssl
import traceback
from collections.abc import Callable, Iterator
from typing import Any

import httpx2
import pytest

from exegesis.api.logs import configure_logging
from exegesis.evaluation.judge import JUDGE_SCHEMA, JudgeQuotaError
from exegesis.generation.ports import LLMError, LLMRequest, Usage
from exegesis.infrastructure.gemini_judge import API_KEY_VARIABLE, GeminiJudge

# Deliberately without the shape of a real key, so that log masking cannot hide a leak.
KEY = "KEY-MARKER-91c4"
PROMPT = "PROMPT-MARKER-5d2e"
PROVIDER_TEXT = "PROVIDER-MARKER-7a10"
REQUEST = LLMRequest(system="system text", user=PROMPT)
REPLY = '{"claims": []}'
URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent"
)

Handler = Callable[[httpx2.Request], httpx2.Response]


def candidate(
    parts: list[dict[str, Any]] | None = None, finish_reason: str = "STOP"
) -> httpx2.Response:
    if parts is None:
        parts = [{"text": "thinking about it", "thought": True}, {"text": REPLY}]
    body = {
        "candidates": [
            {"content": {"role": "model", "parts": parts}, "finishReason": finish_reason}
        ],
        "usageMetadata": {
            "promptTokenCount": 120,
            "candidatesTokenCount": 30,
            "thoughtsTokenCount": 12,
        },
    }
    return httpx2.Response(200, json=body)


def failure(
    status: int, error: dict[str, Any] | None = None, headers: dict[str, str] | None = None
) -> httpx2.Response:
    body = {"error": {"message": f"{PROVIDER_TEXT} {KEY} {PROMPT}", **(error or {})}}
    return httpx2.Response(status, json=body, headers=headers or {})


class Clock:
    """Time that moves only when the adapter sleeps."""

    def __init__(self) -> None:
        self.now = 0.0

    def sleep(self, seconds: float) -> None:
        self.now += seconds


class Server:
    """Answers request ``n`` with reply ``n``, the last one from then on."""

    def __init__(self, *replies: httpx2.Response | Handler) -> None:
        self.clock = Clock()
        self.requests: list[httpx2.Request] = []
        self.times: list[float] = []
        self._replies = replies
        self.transport = httpx2.MockTransport(self._handle)

    def _handle(self, request: httpx2.Request) -> httpx2.Response:
        self.requests.append(request)
        self.times.append(self.clock.now)
        reply = self._replies[min(len(self.requests), len(self._replies)) - 1]
        return reply if isinstance(reply, httpx2.Response) else reply(request)


def adapter(server: Server, usages: list[Usage] | None = None, key: str = KEY) -> GeminiJudge:
    return GeminiJudge(
        key,
        on_usage=None if usages is None else usages.append,
        transport=server.transport,
        sleep=server.clock.sleep,
        clock=lambda: server.clock.now,
    )


@pytest.fixture(autouse=True)
def restore_logging() -> Iterator[None]:
    names = ("", "uvicorn", "uvicorn.error", "uvicorn.access")
    loggers = [logging.getLogger(name) for name in names]
    saved = [(list(item.handlers), item.level, item.propagate) for item in loggers]
    yield
    logging.captureWarnings(False)
    for item, (handlers, level, propagate) in zip(loggers, saved, strict=True):
        item.handlers = handlers
        item.setLevel(level)
        item.propagate = propagate


def test_sends_the_fixed_settings_to_generate_content() -> None:
    server = Server(candidate())

    adapter(server).complete(REQUEST)

    sent = server.requests[0]
    assert str(sent.url) == URL
    assert sent.headers["x-goog-api-key"] == KEY
    assert "authorization" not in sent.headers
    assert json.loads(sent.content) == {
        "systemInstruction": {"parts": [{"text": "system text"}]},
        "contents": [{"role": "user", "parts": [{"text": PROMPT}]}],
        "generationConfig": {
            "maxOutputTokens": 8192,
            "thinkingConfig": {"thinkingLevel": "LOW"},
            "responseFormat": {"text": {"mimeType": "APPLICATION_JSON", "schema": JUDGE_SCHEMA}},
        },
    }
    assert sent.extensions["timeout"] == {"connect": 5.0, "read": 60.0, "write": 60.0, "pool": 60.0}


def test_returns_the_text_of_the_reply_and_skips_thought_parts() -> None:
    assert adapter(Server(candidate())).complete(REQUEST) == REPLY


def test_reports_thought_tokens_as_output() -> None:
    usages: list[Usage] = []

    adapter(Server(candidate()), usages).complete(REQUEST)

    assert usages == [Usage(input_tokens=120, output_tokens=42)]


@pytest.mark.parametrize(
    "limited",
    [
        failure(429, headers={"retry-after": "30"}),
        failure(429, {"details": [{"@type": "type.googleapis.com/x"}, {"retryDelay": "30s"}]}),
    ],
)
def test_waits_the_time_the_server_asks_after_429(limited: httpx2.Response) -> None:
    server = Server(limited, candidate())

    assert adapter(server).complete(REQUEST) == REPLY
    assert server.times == [0.0, 30.0]


def test_retries_a_429_in_the_generate_content_shape() -> None:
    body = {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED"}}
    server = Server(httpx2.Response(429, json=body), candidate())

    assert adapter(server).complete(REQUEST) == REPLY
    assert server.times == [0.0, 10.0]


@pytest.mark.parametrize(
    "exhausted",
    [
        failure(429, {"code": "quota_exceeded"}),
        failure(429, {"details": [{"violations": [{"quotaId": "RequestsPerDayPerModel"}]}]}),
        failure(429, headers={"retry-after": "61"}),
    ],
)
def test_stops_at_once_on_an_exhausted_quota(exhausted: httpx2.Response) -> None:
    server = Server(exhausted)

    with pytest.raises(JudgeQuotaError):
        adapter(server).complete(REQUEST)

    assert server.times == [0.0]
    assert server.clock.now == 0.0


@pytest.mark.parametrize(
    "limited",
    [
        httpx2.Response(429, text="<html>slow down</html>"),
        httpx2.Response(429, json=["not", "an", "object"]),
        httpx2.Response(429, json={"error": "text"}, headers={"retry-after": "nan"}),
        failure(429, {"details": "text"}, {"retry-after": "-5"}),
        failure(429, {"details": [{"retryDelay": 5}]}, {"retry-after": "Tue, 22 Dec 2026"}),
    ],
)
def test_gives_up_after_three_429_replies(limited: httpx2.Response) -> None:
    server = Server(limited)

    with pytest.raises(JudgeQuotaError):
        adapter(server).complete(REQUEST)

    assert server.times == [0.0, 10.0, 30.0]


def test_retries_a_server_error_at_most_three_times() -> None:
    server = Server(failure(503))

    with pytest.raises(LLMError, match="status=503") as raised:
        adapter(server).complete(REQUEST)

    assert server.times == [0.0, 10.0, 30.0]
    assert not isinstance(raised.value, JudgeQuotaError)


@pytest.mark.parametrize("status", [400, 401, 403])
def test_does_not_retry_a_client_error(status: int) -> None:
    server = Server(failure(status))

    with pytest.raises(LLMError, match=f"status={status}"):
        adapter(server).complete(REQUEST)

    assert len(server.requests) == 1


def test_keeps_five_seconds_between_calls() -> None:
    server = Server(candidate())
    judge = adapter(server)

    judge.complete(REQUEST)
    server.clock.now += 2.0
    judge.complete(REQUEST)

    assert server.times == [0.0, 5.0]


@pytest.mark.parametrize(
    ("reply", "kind"),
    [
        (candidate(finish_reason="MAX_TOKENS"), "MAX_TOKENS"),
        (candidate(finish_reason=f"{PROVIDER_TEXT} free text"), "unknown"),
        (httpx2.Response(200, json={"promptFeedback": {"blockReason": "SAFETY"}}), "SAFETY"),
        (httpx2.Response(200, json={"candidates": []}), "no_candidate"),
        (httpx2.Response(200, json=["not", "an", "object"]), "no_candidate"),
        (candidate(parts=[]), "empty_reply"),
        (candidate(parts=[{"text": REPLY, "thought": True}]), "empty_reply"),
        (httpx2.Response(200, text="<html>proxy page</html>"), "JSONDecodeError"),
    ],
)
def test_raises_llm_error_for_an_unusable_reply(reply: httpx2.Response, kind: str) -> None:
    server = Server(reply)

    with pytest.raises(LLMError, match=f"{kind}, status=200"):
        adapter(server).complete(REQUEST)

    assert len(server.requests) == 1


def test_reports_the_tokens_of_a_reply_that_is_thrown_away() -> None:
    usages: list[Usage] = []

    with pytest.raises(LLMError):
        adapter(Server(candidate(finish_reason="MAX_TOKENS")), usages).complete(REQUEST)

    assert len(usages) == 1


def test_raises_llm_error_when_the_provider_times_out() -> None:
    def time_out(request: httpx2.Request) -> httpx2.Response:
        raise httpx2.ReadTimeout("slow", request=request)

    server = Server(time_out)

    with pytest.raises(LLMError, match="ReadTimeout, status=none"):
        adapter(server).complete(REQUEST)

    assert len(server.requests) == 1


def test_does_not_follow_a_redirect_with_the_key() -> None:
    elsewhere = {"location": "https://elsewhere.example/v1beta"}
    server = Server(httpx2.Response(307, headers=elsewhere))

    with pytest.raises(LLMError, match="status=307"):
        adapter(server).complete(REQUEST)

    assert [request.url.host for request in server.requests] == [
        "generativelanguage.googleapis.com"
    ]


@pytest.mark.parametrize("status", [401, 429, 500])
def test_keeps_key_prompt_and_provider_text_out_of_log_and_error(status: int) -> None:
    output = io.StringIO()
    configure_logging(output)
    logging.getLogger().setLevel(logging.DEBUG)

    with pytest.raises(LLMError) as raised:
        adapter(Server(failure(status))).complete(REQUEST)

    logged = output.getvalue()
    assert f"status={status}" in logged
    everything = logged + "".join(traceback.format_exception(raised.value))
    for marker in (KEY, PROMPT, PROVIDER_TEXT):
        assert marker not in everything


def test_keeps_a_key_that_cannot_go_in_a_header_out_of_the_error() -> None:
    with pytest.raises(LLMError) as raised:
        adapter(Server(candidate()), key=f"{KEY}-ş").complete(REQUEST)

    assert KEY not in "".join(traceback.format_exception(raised.value))


def test_takes_the_key_from_its_own_variable() -> None:
    server = Server(candidate())

    GeminiJudge.from_environment(
        {API_KEY_VARIABLE: KEY}, transport=server.transport, sleep=server.clock.sleep
    ).complete(REQUEST)

    assert server.requests[0].headers["x-goog-api-key"] == KEY


@pytest.mark.parametrize("environment", [{}, {API_KEY_VARIABLE: "  "}])
def test_does_not_start_without_its_own_key(
    environment: dict[str, str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "OTHER-KEY")
    monkeypatch.setenv("GOOGLE_API_KEY", "OTHER-KEY")
    environment = {**environment, "GEMINI_API_KEY": "OTHER-KEY", "GOOGLE_API_KEY": "OTHER-KEY"}

    with pytest.raises(LLMError, match=API_KEY_VARIABLE):
        GeminiJudge.from_environment(environment)


def test_ignores_proxy_variables(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HTTPS_PROXY", "http://proxy.example:8080")

    # No public way to read this back, so the test reaches into the client.
    assert not GeminiJudge(KEY)._client._mounts


def test_verifies_certificates_and_requires_tls_1_3() -> None:
    context = GeminiJudge(KEY)._client._transport._pool._ssl_context  # type: ignore[attr-defined]

    assert context.verify_mode is ssl.CERT_REQUIRED
    assert context.check_hostname is True
    assert context.minimum_version is ssl.TLSVersion.TLSv1_3
