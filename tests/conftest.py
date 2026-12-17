import sys
from collections.abc import Iterator

import pytest

from exegesis.infrastructure.bge_m3 import BgeM3Embedder


@pytest.fixture(scope="session")
def bge_m3_embedder() -> BgeM3Embedder:
    """One loaded bge-m3 adapter for the whole test session (ADR-0002).

    The adapter must be the first code to import ``huggingface_hub``: it sets
    ``HF_HUB_OFFLINE`` before that import and refuses to load otherwise. Embedding
    once here makes it so, before any test body imports the library. Missing
    libraries or model files are errors, never skips.
    """
    embedder = BgeM3Embedder()
    embedder.embed(["yıllık ücretli izin"])
    return embedder


@pytest.fixture(autouse=True)
def restore_excepthook() -> Iterator[None]:
    """``cli.main`` installs the uncaught-error hook; no test may leave it installed."""
    saved = sys.excepthook
    yield
    sys.excepthook = saved
