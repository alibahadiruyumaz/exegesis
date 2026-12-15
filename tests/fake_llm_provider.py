"""An in-memory LLMProvider for tests (ADR-0006 "Test dublörleri").

It implements the real port and keeps no call record. It answers with the given
replies in order; asking past the last one raises ``LLMError``, so an extra call
shows up as a failure or a changed result, not as a count.
"""

from collections import deque
from collections.abc import Sequence

from exegesis.generation.ports import LLMError, LLMRequest


class FakeLLMProvider:
    def __init__(self, replies: Sequence[str]) -> None:
        self._replies = deque(replies)

    def complete(self, request: LLMRequest) -> str:
        if not self._replies:
            raise LLMError("the fake provider has no reply left")
        return self._replies.popleft()
