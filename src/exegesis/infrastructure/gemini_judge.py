"""Gemini as the judge model, behind the ``LLMProvider`` port (ADR-0003).

The key goes in a header to one fixed URL: redirects are not followed, and proxy and
netrc settings of the environment are not used. Nothing of the request, the key or the
provider's reply text reaches a log or an error message.

429 and 5xx replies are tried ``MAX_ATTEMPTS`` times in total. A 429 ends the run
(``JudgeQuotaError``) when it does not clear, asks for more than ``MAX_WAIT_SECONDS``
or names a daily quota. The shape of a 429 body is not documented for this endpoint,
so every part of it is optional here.
"""

import logging
import math
import re
import ssl
import time
from collections.abc import Callable, Mapping
from typing import NoReturn

import httpx2

from exegesis.evaluation.judge import JUDGE_SCHEMA, JudgeQuotaError
from exegesis.generation.ports import LLMError, LLMRequest, Usage

logger = logging.getLogger(__name__)

API_KEY_VARIABLE = "EXEGESIS_JUDGE_API_KEY"
MODEL = "gemini-3.5-flash-lite"
URL = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
THINKING_LEVEL = "LOW"
MAX_OUTPUT_TOKENS = 8192
TIMEOUT_SECONDS = 60.0  # each network wait, not a whole call
CONNECT_TIMEOUT_SECONDS = 5.0
MIN_INTERVAL_SECONDS = 5.0  # between two requests: the free tier allows 15 a minute
MAX_ATTEMPTS = 3
BACKOFF_SECONDS = 10.0  # times the attempt number, when the server names no wait
MAX_WAIT_SECONDS = 60.0


def _ssl_context() -> ssl.SSLContext:
    context = ssl.create_default_context()  # verifies the certificate and the host name
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    return context


class GeminiJudge:
    """One reply of the judge per ``complete`` call."""

    def __init__(
        self,
        api_key: str,
        on_usage: Callable[[Usage], None] | None = None,
        transport: httpx2.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        """``transport`` replaces the network in tests; TLS settings apply without it."""
        if not api_key.strip():
            raise LLMError(f"{API_KEY_VARIABLE} is not set")
        self._api_key = api_key
        self._on_usage = on_usage
        self._sleep = sleep
        self._clock = clock
        self._last_sent: float | None = None
        self._client = httpx2.Client(
            verify=_ssl_context(),
            follow_redirects=False,
            trust_env=False,
            timeout=httpx2.Timeout(TIMEOUT_SECONDS, connect=CONNECT_TIMEOUT_SECONDS),
            transport=transport,
        )

    @classmethod
    def from_environment(
        cls,
        environment: Mapping[str, str],
        on_usage: Callable[[Usage], None] | None = None,
        transport: httpx2.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> "GeminiJudge":
        """Read the key from ``EXEGESIS_JUDGE_API_KEY`` and nothing else."""
        key = environment.get(API_KEY_VARIABLE, "")
        return cls(key, on_usage, transport, sleep, clock)

    def complete(self, request: LLMRequest) -> str:
        body = _request_body(request)
        attempt = 1
        while True:
            response = self._send(body)
            status = response.status_code
            if status == 200:
                return self._read(response)
            if status == 429:
                wait = _wait_after_429(response, attempt)
            elif status >= 500 and attempt < MAX_ATTEMPTS:
                wait = BACKOFF_SECONDS * attempt
            else:
                _fail("http_error", status)
            self._sleep(wait)
            attempt += 1

    def _send(self, body: dict[str, object]) -> httpx2.Response:
        if self._last_sent is not None:
            remaining = self._last_sent + MIN_INTERVAL_SECONDS - self._clock()
            if remaining > 0:
                self._sleep(remaining)
        self._last_sent = self._clock()
        try:
            return self._client.post(URL, headers={"x-goog-api-key": self._api_key}, json=body)
        except (httpx2.HTTPError, ValueError) as error:
            # "from None" in _fail: the error carries the request.
            _fail(type(error).__name__, None)

    def _read(self, response: httpx2.Response) -> str:
        try:
            data = _as_dict(response.json())
        except ValueError as error:
            _fail(type(error).__name__, 200)
        self._report_usage(_as_dict(data.get("usageMetadata")))
        candidate = _as_dict(next(iter(_as_list(data.get("candidates"))), None))
        if candidate.get("finishReason") != "STOP":
            blocked = _as_dict(data.get("promptFeedback")).get("blockReason")
            _fail(_reason(candidate.get("finishReason") or blocked), 200)
        parts = _as_list(_as_dict(candidate.get("content")).get("parts"))
        text = "".join(
            str(part.get("text", "")) for part in map(_as_dict, parts) if not part.get("thought")
        )
        if not text.strip():
            _fail("empty_reply", 200)
        return text

    def _report_usage(self, usage: dict[str, object]) -> None:
        """Thought tokens count as output. A reply that is thrown away counts too."""
        if self._on_usage is None or not usage:
            return
        self._on_usage(
            Usage(
                _count(usage.get("promptTokenCount")),
                _count(usage.get("candidatesTokenCount")) + _count(usage.get("thoughtsTokenCount")),
            )
        )


def _request_body(request: LLMRequest) -> dict[str, object]:
    return {
        "systemInstruction": {"parts": [{"text": request.system}]},
        "contents": [{"role": "user", "parts": [{"text": request.user}]}],
        "generationConfig": {
            "maxOutputTokens": MAX_OUTPUT_TOKENS,
            "thinkingConfig": {"thinkingLevel": THINKING_LEVEL},
            "responseFormat": {"text": {"mimeType": "APPLICATION_JSON", "schema": JUDGE_SCHEMA}},
        },
    }


def _wait_after_429(response: httpx2.Response, attempt: int) -> float:
    """Seconds to wait before the next attempt, or ``JudgeQuotaError`` if there is none."""
    try:
        error = _as_dict(_as_dict(response.json()).get("error"))
    except ValueError:
        error = {}
    details = [_as_dict(item) for item in _as_list(error.get("details"))]
    wait = _seconds(response.headers.get("retry-after"))
    for item in details:
        delay = item.get("retryDelay")
        if wait is None and isinstance(delay, str):
            wait = _seconds(delay.removesuffix("s"))
    if wait is None:
        wait = BACKOFF_SECONDS * attempt
    daily = error.get("code") == "quota_exceeded" or any(
        "PerDay" in str(_as_dict(violation).get("quotaId"))
        for item in details
        for violation in _as_list(item.get("violations"))
    )
    if daily or wait > MAX_WAIT_SECONDS or attempt >= MAX_ATTEMPTS:
        logger.error("judge quota exhausted: status=429 attempt=%s", attempt)
        raise JudgeQuotaError("judge quota exhausted (status=429)")
    return wait


def _seconds(value: str | None) -> float | None:
    """A wait the server named, if it is a number of seconds that can be waited."""
    try:
        seconds = float(value or "")
    except ValueError:
        return None
    return seconds if math.isfinite(seconds) and seconds >= 0 else None


def _as_dict(value: object) -> dict[str, object]:
    return value if isinstance(value, dict) else {}


def _as_list(value: object) -> list[object]:
    return value if isinstance(value, list) else []


def _count(value: object) -> int:
    return value if isinstance(value, int) else 0


def _reason(value: object) -> str:
    """The provider's enum name; any other text stays out of the log."""
    if value is None:
        return "no_candidate"
    text = str(value)
    return text if re.fullmatch(r"[A-Z_]+", text) else "unknown"


def _fail(kind: str, status: int | None) -> NoReturn:
    status_text = "none" if status is None else str(status)
    logger.error("judge call failed: type=%s status=%s", kind, status_text)
    raise LLMError(f"judge call failed ({kind}, status={status_text})") from None
