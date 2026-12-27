"""Limits how often one client address may call a path."""

from collections import deque
from collections.abc import Callable
from math import ceil

from starlette.types import ASGIApp, Receive, Scope, Send

from exegesis.api.errors import error_response


class SlidingWindowLimiter:
    """At most ``limit`` accepted calls per key in any ``window`` seconds.

    No more than ``max_keys`` keys are remembered; while the table is full a new key is
    refused until the next sweep, which may or may not make room.

    Held in memory and not locked: ``acquire`` never awaits, so on one event loop the check
    and the record cannot be interleaved.
    """

    def __init__(
        self, limit: int, window: float, clock: Callable[[], float], max_keys: int
    ) -> None:
        self._limit = limit
        self._window = window
        self._clock = clock
        self._max_keys = max_keys
        self._hits: dict[str, deque[float]] = {}
        self._last_sweep = float("-inf")

    def acquire(self, key: str) -> int | None:
        """Record the call and return None, or return the seconds to wait."""
        now = self._clock()
        self._forget_expired(now)
        hits = self._hits.get(key)
        if hits is None:
            if len(self._hits) >= self._max_keys:
                # The last sweep is younger than the window, so this is from 1 to the window.
                return ceil(self._window - (now - self._last_sweep))
            hits = self._hits[key] = deque()
        while hits and now - hits[0] >= self._window:
            hits.popleft()
        if len(hits) >= self._limit:
            # The oldest call is younger than the window, so this is at least 1.
            return ceil(self._window - (now - hits[0]))
        hits.append(now)
        return None

    def _forget_expired(self, now: float) -> None:
        # A pass over every key, so it runs at most once per window.
        if now - self._last_sweep < self._window:
            return
        self._hits = {
            key: hits for key, hits in self._hits.items() if now - hits[-1] < self._window
        }
        self._last_sweep = now

    def __len__(self) -> int:
        """How many keys are remembered."""
        return len(self._hits)


class RateLimitMiddleware:
    """Pure ASGI, so a request is counted even when its body cannot be parsed.

    The address is the one the server reports; no header is read.
    """

    def __init__(self, app: ASGIApp, limiter: SlidingWindowLimiter, path: str) -> None:
        self.app = app
        self.limiter = limiter
        self.path = path

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # Behind a root path the server's path includes it; routing strips it, so do we.
        if (
            scope["type"] == "http"
            and scope["path"].removeprefix(scope.get("root_path", "")) == self.path
        ):
            client = scope.get("client")
            wait = self.limiter.acquire(client[0] if client else "unknown")
            if wait is not None:
                response = error_response(429, "too_many_requests", {"Retry-After": str(wait)})
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)
