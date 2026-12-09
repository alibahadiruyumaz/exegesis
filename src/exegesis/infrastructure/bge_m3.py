"""Local bge-m3 adapter for the ``Embedder`` port (ADR-0002).

The model runs on this machine from files already in the Hugging Face cache; it
never reaches the network. ``sentence_transformers`` and ``torch`` are imported
only when the first text is embedded, so importing this module is cheap and the
default install (without the ``embedding`` group) can still import it.

Loading is guarded in a fixed order (``_load``):

1. Refuse if ``TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD`` is set to anything but a known
   false value: the weights file is a pickle and must load with ``weights_only``.
2. Set ``HF_HUB_OFFLINE=1`` and ``USE_HUB_KERNELS=0`` in this process's
   environment, overwriting any earlier value. Both are read when their library
   is imported, so this has to happen before the import below.
3. Import the libraries and check that ``huggingface_hub`` really is offline
   (it is not if something imported it before step 2).
4. Construct the model with a pinned revision and ``trust_remote_code=False``.

Every failure leaves this module as ``EmbeddingError`` with fixed text and, for
library errors, only the error's class name: library messages can quote cache
paths, which contain the user name.
"""

import logging
import math
import os
import time
from collections.abc import Iterable, Sequence
from typing import Any

from exegesis.ingestion.ports import (
    EMBEDDING_DIMENSION,
    EMBEDDING_NORM_TOLERANCE,
    EmbeddingError,
    EmbeddingIdentity,
)

logger = logging.getLogger(__name__)

MODEL_ID = "BAAI/bge-m3"
REVISION = "5617a9f61b028005a4858fdac845db406aefb181"
DEFAULT_BATCH_SIZE = 1
"""Measured on CPU (ADR-0002, "Adaptör ölçümleri"): batch 1 was the fastest and the
smallest batch within 20 % of the fastest. Larger batches were not faster."""

_WEIGHTS_ONLY_OVERRIDE = "TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD"
_FALSE_VALUES = frozenset({"", "0", "false", "no", "n"})


def _refuse_weights_only_override() -> None:
    value = os.environ.get(_WEIGHTS_ONLY_OVERRIDE)
    if value is not None and value.strip().lower() not in _FALSE_VALUES:
        raise EmbeddingError(
            f"{_WEIGHTS_ONLY_OVERRIDE} is set; refusing to load the pickle-format model"
        )


def _require_offline(flag: object) -> None:
    if flag is not True:
        raise EmbeddingError(
            "HF_HUB_OFFLINE is not in effect: huggingface_hub was imported before the "
            "adapter could set it, so it may reach the network. Import huggingface_hub only "
            "after the first embed call. Refusing to load"
        )


def _load_kwargs(revision: str = REVISION) -> dict[str, Any]:
    """The only arguments the model is constructed with. ``weights_only`` is never given."""
    return {
        "revision": revision,
        "local_files_only": True,
        "trust_remote_code": False,
        "device": "cpu",
        "model_kwargs": {"use_kernels": False},
    }


def _load(revision: str = REVISION) -> Any:
    """Guard, import and construct the model; ``revision`` exists only for tests."""
    _refuse_weights_only_override()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["USE_HUB_KERNELS"] = "0"
    try:
        import huggingface_hub.constants as hub_constants
        from sentence_transformers import SentenceTransformer
    except ImportError:
        raise EmbeddingError(
            "the embedding group is not installed: uv sync --locked --group embedding"
        ) from None
    except Exception as error:  # e.g. a torch DLL failure (OSError) quoting a path
        raise EmbeddingError(
            f"cannot import the embedding libraries ({type(error).__name__})"
        ) from None
    _require_offline(hub_constants.HF_HUB_OFFLINE)
    started = time.perf_counter()
    try:
        model = SentenceTransformer(MODEL_ID, **_load_kwargs(revision))
    except Exception as error:  # library errors vary; only the class name is kept
        raise EmbeddingError(f"cannot load bge-m3 ({type(error).__name__})") from None
    logger.info("bge-m3 loaded in %.1f s", time.perf_counter() - started)
    return model


def _check_vector(vector: tuple[float, ...]) -> None:
    if len(vector) != EMBEDDING_DIMENSION:
        raise EmbeddingError(f"the model returned a vector of length {len(vector)}")
    if not all(math.isfinite(x) for x in vector):
        raise EmbeddingError("the model returned a vector with a non-finite component")
    norm = math.sqrt(math.fsum(x * x for x in vector))
    if abs(norm - 1.0) > EMBEDDING_NORM_TOLERANCE:
        raise EmbeddingError("the model returned a vector that is not unit length")


def _validated(rows: Iterable[Iterable[float]], count: int) -> list[tuple[float, ...]]:
    """Convert to plain float tuples and enforce the ``Embedder`` contract."""
    vectors = [tuple(float(x) for x in row) for row in rows]
    if len(vectors) != count:
        raise EmbeddingError(f"the model returned {len(vectors)} vectors for {count} texts")
    for vector in vectors:
        _check_vector(vector)
    return vectors


class BgeM3Embedder:
    """``Embedder`` backed by the local bge-m3 model; loads it on first use."""

    def __init__(self, batch_size: int = DEFAULT_BATCH_SIZE) -> None:
        self._batch_size = batch_size
        self._model: Any = None

    @property
    def identity(self) -> EmbeddingIdentity:
        return EmbeddingIdentity(MODEL_ID, REVISION)

    def embed(self, texts: Sequence[str]) -> list[tuple[float, ...]]:
        if not texts:
            return []
        if self._model is None:
            self._model = _load()
        try:
            rows = self._model.encode(
                list(texts),
                batch_size=self._batch_size,
                normalize_embeddings=True,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
        except Exception as error:  # library errors vary; only the class name is kept
            raise EmbeddingError(f"embedding failed ({type(error).__name__})") from None
        return _validated(rows, len(texts))
