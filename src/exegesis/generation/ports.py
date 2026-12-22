"""Interfaces the generation layer needs from the outside (ADR-0003).

The generation layer owns these interfaces; adapters in ``exegesis.infrastructure``
implement them. Generation never imports an LLM SDK or a database driver.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from exegesis.generation.models import Passage
from exegesis.retrieval.ports import RetrievedChunk


class LLMError(RuntimeError):
    """The model cannot be reached or returned no usable text.

    The message never carries the API key, request text or the SDK's error text.
    ``kind`` names the failure where the adapter knows it (``"refusal"`` when the
    provider declined to answer); it is empty otherwise.
    """

    def __init__(self, message: str, kind: str = "") -> None:
        super().__init__(message)
        self.kind = kind


@dataclass(frozen=True, slots=True)
class LLMRequest:
    """One request to the model.

    ``system`` is the fixed instruction. ``user`` carries the question and the
    passages. User input never goes into ``system``.
    """

    system: str
    user: str


@dataclass(frozen=True, slots=True)
class Usage:
    """The tokens one reply was billed for."""

    input_tokens: int
    output_tokens: int


class LLMProvider(Protocol):
    """A language model behind a single call."""

    def complete(self, request: LLMRequest) -> str:
        """Return the model's raw reply text. Raises ``LLMError`` on failure."""
        ...


class PassageSource(Protocol):
    """Looks up the text of retrieved chunks.

    ``RetrievedChunk`` carries no text, so the answer step needs this port.
    """

    def passages(self, chunks: Sequence[RetrievedChunk]) -> list[Passage]:
        """Return one passage per chunk, in the order and number given.

        Raises ``LookupError`` if a chunk is unknown to the source.
        """
        ...
