"""Claude behind the ``LLMProvider`` port (ADR-0003).

The client is pinned to one host and one key: ``ANTHROPIC_*`` variables do not change
where a request goes or how it authenticates, and redirects are not followed, so the key
is never sent elsewhere. ``ANTHROPIC_CUSTOM_HEADERS`` can add other headers, not a credential.

Time limits: ``timeout_seconds`` bounds each network wait, not a whole call, and the SDK
obeys a ``retry-after`` header without an upper bound while it has retries left. Retries are
therefore off unless the caller asks for them (ADR-0003).
"""

import logging
import ssl
from collections.abc import Callable, Mapping
from typing import NoReturn

import anthropic
import httpx2

from exegesis.generation.parse import REPLY_SCHEMA
from exegesis.generation.ports import LLMError, LLMRequest, Usage

logger = logging.getLogger(__name__)

API_KEY_VARIABLE = "EXEGESIS_LLM_API_KEY"
BASE_URL = "https://api.anthropic.com"
MODEL = "claude-haiku-5-5"
# List price for prompts up to 100,000 tokens (platform.claude.com pricing, 22 December 2026).
USD_PER_MILLION_INPUT_TOKENS = 0.10
USD_PER_MILLION_OUTPUT_TOKENS = 0.50
MAX_TOKENS = 4096  # thinking counts toward it
OUTPUT_CONFIG: anthropic.types.OutputConfigParam = {
    "effort": "low",
    "format": {"type": "json_schema", "schema": REPLY_SCHEMA},
}
TIMEOUT_SECONDS = 30.0
CONNECT_TIMEOUT_SECONDS = 5.0
DEFAULT_MAX_RETRIES = 0  # POST /ask: a client is waiting
EVAL_MAX_RETRIES = 2


def _ssl_context() -> ssl.SSLContext:
    context = ssl.create_default_context()  # verifies the certificate and the host name
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    return context


def _only_credential(api_key: str) -> Callable[[httpx2.Request], None]:
    """Make ``api_key`` the one credential of a request, whatever the environment added.

    The SDK merges ``ANTHROPIC_CUSTOM_HEADERS`` over its own headers, so a credential there
    would replace the key or travel with it. This runs last, just before the request is sent.
    """

    def apply(request: httpx2.Request) -> None:
        # Header names are case-insensitive here: every spelling is removed.
        request.headers.pop("x-api-key", None)
        request.headers["Authorization"] = f"Bearer {api_key}"

    return apply


class AnthropicLLM:
    """One request to Claude per ``complete`` call, plus ``max_retries`` retries by the SDK."""

    def __init__(
        self,
        api_key: str,
        on_usage: Callable[[Usage], None] | None = None,
        transport: httpx2.BaseTransport | None = None,
        max_retries: int = DEFAULT_MAX_RETRIES,
        timeout_seconds: float = TIMEOUT_SECONDS,
    ) -> None:
        """``transport`` replaces the network in tests; TLS settings apply without it."""
        if not api_key.strip():
            # The SDK would look for another credential in the environment.
            raise LLMError(f"{API_KEY_VARIABLE} is not set")
        # At debug level the SDK logs the whole request, the question included.
        logging.getLogger("anthropic").setLevel(logging.WARNING)
        options: dict[str, object] = {
            "verify": _ssl_context(),
            "follow_redirects": False,
            "event_hooks": {"request": [_only_credential(api_key)]},
        }
        if transport is not None:
            options["transport"] = transport
        self._client = anthropic.Anthropic(
            api_key=api_key,
            base_url=BASE_URL,
            timeout=httpx2.Timeout(timeout_seconds, connect=CONNECT_TIMEOUT_SECONDS),
            max_retries=max_retries,
            open_telemetry=False,
            http_client=anthropic.DefaultHttpxClient(**options),  # type: ignore[arg-type]
        )
        self._on_usage = on_usage

    @classmethod
    def from_environment(
        cls,
        environment: Mapping[str, str],
        on_usage: Callable[[Usage], None] | None = None,
        transport: httpx2.BaseTransport | None = None,
        max_retries: int = DEFAULT_MAX_RETRIES,
        timeout_seconds: float = TIMEOUT_SECONDS,
    ) -> "AnthropicLLM":
        """Read the key from ``EXEGESIS_LLM_API_KEY`` and nothing else."""
        key = environment.get(API_KEY_VARIABLE, "")
        return cls(key, on_usage, transport, max_retries, timeout_seconds)

    def complete(self, request: LLMRequest) -> str:
        try:
            response = self._client.messages.create(
                model=MODEL,
                max_tokens=MAX_TOKENS,
                system=request.system,
                messages=[{"role": "user", "content": request.user}],
                thinking={"type": "adaptive"},
                output_config=OUTPUT_CONFIG,
            )
        except (anthropic.AnthropicError, ValueError) as error:
            # "from None": the SDK's error carries the request and the provider's text.
            _fail(
                type(error).__name__,
                getattr(error, "status_code", None),
                getattr(error, "request_id", None),
            )
        if not isinstance(response, anthropic.types.Message):
            _fail("not_a_message", 200, None)
        if self._on_usage is not None:
            self._on_usage(Usage(response.usage.input_tokens, response.usage.output_tokens))
        if response.stop_reason != "end_turn":
            _fail(str(response.stop_reason), 200, response._request_id)
        text = "".join(block.text for block in response.content if block.type == "text")
        if not text.strip():
            _fail("empty_reply", 200, response._request_id)
        return text


def _fail(kind: str, status: int | None, request_id: str | None) -> NoReturn:
    """Log what the provider's support needs, and nothing of the request or the key."""
    status_text = "none" if status is None else str(status)
    request_id = request_id or "none"
    logger.error(
        "llm call failed: type=%s status=%s provider_request_id=%s", kind, status_text, request_id
    )
    raise LLMError(
        f"llm call failed ({kind}, status={status_text}, request_id={request_id})", kind
    ) from None
