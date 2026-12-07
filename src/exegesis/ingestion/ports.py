"""Interfaces the ingestion layer needs from the outside (ADR-0006).

The ingestion layer owns these interfaces; storage adapters in
``exegesis.infrastructure`` implement them. Ingestion never imports a driver.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from exegesis.ingestion.models import Chunk, LawSource


@dataclass(frozen=True, slots=True)
class StoredHashes:
    """What the store recorded for a law at its last write."""

    text_sha256: str
    chunk_set_hash: str


class StorageError(RuntimeError):
    """The store cannot be used. The message never carries connection details."""


class ChunkStore(Protocol):
    """Persistent storage for laws and their chunks."""

    def stored_hashes(self, kanun_no: int) -> StoredHashes | None:
        """Return the hashes stored for the law, or None if it was never written."""
        ...

    def replace_law(
        self,
        source: LawSource,
        chunks: Sequence[Chunk],
        chunk_set_hash: str,
        chunk_char_limit: int,
    ) -> None:
        """Write the law row and replace all of its chunks, in one transaction."""
        ...

    def update_law_metadata(self, source: LawSource, chunk_char_limit: int) -> bool:
        """Bring the law row's name, dates and chunk limit in line with the inputs.

        Called when the stored text and chunk set are unchanged. The chunk limit
        is recorded here too: a new limit can leave every chunk the same, and the
        row must still show the limit in use.

        Returns True if a value changed, False if the row already matched.
        """
        ...
