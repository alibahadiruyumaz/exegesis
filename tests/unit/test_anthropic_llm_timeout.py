"""The time one call of the Claude adapter may wait. Only a local socket is contacted."""

import socket
import time
from typing import Any

import httpx2
import pytest

from exegesis.generation.ports import LLMError, LLMRequest
from exegesis.infrastructure.anthropic_llm import API_KEY_VARIABLE, AnthropicLLM

KEY = "KEY-MARKER-91c4"
REQUEST = LLMRequest(system="system text", user="user text")


class Recorder(httpx2.BaseTransport):
    """Keeps the timeouts of the last request and fails it."""

    def __init__(self) -> None:
        self.timeouts: dict[str, Any] = {}

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        self.timeouts = dict(request.extensions["timeout"])
        raise httpx2.ConnectError("no network in tests", request=request)


class LocalServer(httpx2.BaseTransport):
    """Sends every request to a local port, with a real socket and the request's timeouts."""

    def __init__(self, port: int) -> None:
        self._port = port
        self._inner = httpx2.HTTPTransport(trust_env=False)

    def handle_request(self, request: httpx2.Request) -> httpx2.Response:
        request.url = request.url.copy_with(scheme="http", host="127.0.0.1", port=self._port)
        return self._inner.handle_request(request)


def test_the_given_timeout_reaches_the_request() -> None:
    transport = Recorder()
    llm = AnthropicLLM.from_environment(
        {API_KEY_VARIABLE: KEY}, transport=transport, timeout_seconds=15.0
    )

    with pytest.raises(LLMError):
        llm.complete(REQUEST)

    assert transport.timeouts["read"] == 15.0
    assert transport.timeouts["connect"] == 5.0


def test_the_default_timeout_is_unchanged() -> None:
    transport = Recorder()

    with pytest.raises(LLMError):
        AnthropicLLM(KEY, transport=transport).complete(REQUEST)

    assert transport.timeouts["read"] == 30.0
    assert transport.timeouts["connect"] == 5.0


def test_a_model_that_never_answers_ends_with_an_error_within_the_timeout() -> None:
    with socket.create_server(("127.0.0.1", 0)) as silent:  # connects, then says nothing
        transport = LocalServer(silent.getsockname()[1])
        llm = AnthropicLLM(KEY, transport=transport, timeout_seconds=0.2)
        started = time.monotonic()

        with pytest.raises(LLMError, match="APITimeoutError"):
            llm.complete(REQUEST)

        assert time.monotonic() - started < 5  # far below the default of 30
