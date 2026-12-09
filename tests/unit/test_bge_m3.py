"""Model-free tests for the bge-m3 adapter (ADR-0002 "Bağımlılık ve güvenli yükleme").

The real model is never loaded here. Where the adapter reaches the third-party
libraries, small stand-in modules are put into ``sys.modules`` (restored after
each test). Rule (acceptance 17): a stand-in only returns a value or raises an
error. It keeps no call record and tests never verify how it was called; they
assert on what the adapter returns or raises.
"""

import math
import os
import subprocess
import sys
import types
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from exegesis.infrastructure.bge_m3 import (
    MODEL_ID,
    REVISION,
    BgeM3Embedder,
    _load,
    _load_kwargs,
    _require_offline,
    _validated,
)
from exegesis.ingestion.ports import (
    EMBEDDING_DIMENSION,
    EMBEDDING_NORM_TOLERANCE,
    EmbeddingError,
)

GATE = "TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD"
ENV_NAMES = ("HF_HUB_OFFLINE", "USE_HUB_KERNELS", GATE)
ADR = (
    Path(__file__).resolve().parents[2]
    / "docs"
    / "adr"
    / "0002-hibrit-arama-ve-embedding-modeli.md"
)


@pytest.fixture(autouse=True)
def isolated_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Start every test without the three variables and restore them afterwards.

    setenv then delenv: setenv records the original state (even "absent"), so a
    value the adapter writes later is rolled back when the test ends.
    """
    for name in ENV_NAMES:
        monkeypatch.setenv(name, "recorded")
        monkeypatch.delenv(name)


@pytest.fixture
def no_embedding_libs(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make ``import sentence_transformers`` and ``import huggingface_hub`` fail."""
    for name in ("sentence_transformers", "huggingface_hub"):
        monkeypatch.setitem(sys.modules, name, None)


class StubModel:
    """Stands in for a loaded SentenceTransformer; returns rows or raises, keeps no record.

    Like the real ``encode`` it returns unit-length rows only when asked to
    normalize; otherwise the rows are twice as long as they should be.
    """

    def __init__(self, rows: list[list[float]] | None = None, error: Exception | None = None):
        self.rows = rows
        self.error = error

    def encode(
        self, texts: Sequence[str], *, normalize_embeddings: bool = False, **_other: Any
    ) -> list[list[float]]:
        if self.error is not None:
            raise self.error
        if self.rows is not None:
            return self.rows
        scale = 1.0 if normalize_embeddings else 2.0
        return [[x * scale for x in unit_row()] for _ in texts]


class StubLoader:
    """Stands in for the SentenceTransformer class: returns a model or raises.

    With ``cached_revision`` it behaves like the real class offline: only that
    revision loads, and only when the caller asked for local files only.
    """

    def __init__(
        self,
        model: StubModel | None = None,
        error: Exception | None = None,
        cached_revision: str | None = None,
    ) -> None:
        self.model = model or StubModel()
        self.error = error
        self.cached_revision = cached_revision

    def __call__(self, name: str, **kwargs: Any) -> StubModel:
        if self.error is not None:
            raise self.error
        if self.cached_revision is not None and not (
            kwargs.get("local_files_only") is True
            and kwargs.get("revision") == self.cached_revision
        ):
            raise OSError("not in the local cache")
        return self.model


def unit_row() -> list[float]:
    return [1.0] + [0.0] * (EMBEDDING_DIMENSION - 1)


def install_libs(monkeypatch: pytest.MonkeyPatch, loader: StubLoader, *, offline: bool) -> None:
    hub = types.ModuleType("huggingface_hub")
    constants = types.ModuleType("huggingface_hub.constants")
    constants.HF_HUB_OFFLINE = offline  # type: ignore[attr-defined]
    hub.constants = constants  # type: ignore[attr-defined]
    transformers = types.ModuleType("sentence_transformers")
    transformers.SentenceTransformer = loader  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "huggingface_hub", hub)
    monkeypatch.setitem(sys.modules, "huggingface_hub.constants", constants)
    monkeypatch.setitem(sys.modules, "sentence_transformers", transformers)


def row_with_norm(norm: float) -> list[float]:
    return [norm] + [0.0] * (EMBEDDING_DIMENSION - 1)


# Port additions


def test_embedding_error_is_a_runtime_error() -> None:
    assert issubclass(EmbeddingError, RuntimeError)


# Importing the module must stay cheap and library-free


def test_importing_the_adapter_does_not_import_the_embedding_libraries() -> None:
    script = (
        "import sys\n"
        "import exegesis.infrastructure.bge_m3\n"
        "heavy = {'torch', 'transformers', 'sentence_transformers', 'huggingface_hub'}\n"
        "print(sorted(heavy & set(sys.modules)))\n"
    )

    done = subprocess.run(
        [sys.executable, "-c", script], capture_output=True, text=True, check=True
    )

    assert done.stdout.strip() == "[]"


# Nothing to embed: the model is not loaded


def test_returns_no_vectors_for_no_texts_without_loading_the_model(
    no_embedding_libs: None,
) -> None:
    assert BgeM3Embedder().embed([]) == []


# Gate: TORCH_FORCE_NO_WEIGHTS_ONLY_LOAD


@pytest.mark.parametrize("value", ["1", "true", "TRUE", " yes ", "y", "anything-else"])
def test_refuses_to_load_when_the_weights_only_override_is_set(
    monkeypatch: pytest.MonkeyPatch, no_embedding_libs: None, value: str
) -> None:
    monkeypatch.setenv(GATE, value)

    with pytest.raises(EmbeddingError, match=GATE):
        BgeM3Embedder().embed(["x"])

    assert "HF_HUB_OFFLINE" not in os.environ
    assert "USE_HUB_KERNELS" not in os.environ


def test_refusal_message_never_carries_the_variable_value(
    monkeypatch: pytest.MonkeyPatch, no_embedding_libs: None
) -> None:
    monkeypatch.setenv(GATE, "canary-7f3a9")

    with pytest.raises(EmbeddingError, match=GATE) as raised:
        BgeM3Embedder().embed(["x"])

    assert "canary-7f3a9" not in str(raised.value)


@pytest.mark.parametrize("value", ["0", "false", "False ", "no", "n", ""])
def test_passes_the_gate_when_the_weights_only_override_is_off(
    monkeypatch: pytest.MonkeyPatch, no_embedding_libs: None, value: str
) -> None:
    monkeypatch.setenv(GATE, value)

    with pytest.raises(EmbeddingError, match="--group embedding"):
        BgeM3Embedder().embed(["x"])


def test_passes_the_gate_when_the_override_is_not_defined(no_embedding_libs: None) -> None:
    with pytest.raises(EmbeddingError, match="--group embedding"):
        BgeM3Embedder().embed(["x"])


# Environment order and restoration


def test_sets_offline_and_kernel_variables_before_importing_the_libraries(
    monkeypatch: pytest.MonkeyPatch, no_embedding_libs: None
) -> None:
    monkeypatch.setenv("HF_HUB_OFFLINE", "0")
    monkeypatch.setenv("USE_HUB_KERNELS", "1")

    with pytest.raises(EmbeddingError, match="--group embedding"):
        BgeM3Embedder().embed(["x"])

    assert os.environ["HF_HUB_OFFLINE"] == "1"
    assert os.environ["USE_HUB_KERNELS"] == "0"


def test_a_test_that_lets_the_adapter_write_the_environment_leaves_no_trace() -> None:
    before = {name: os.environ.get(name) for name in ENV_NAMES}

    with pytest.MonkeyPatch.context() as inner:
        for name in ENV_NAMES:
            inner.setenv(name, "recorded")
            inner.delenv(name)
        inner.setitem(sys.modules, "sentence_transformers", None)
        inner.setitem(sys.modules, "huggingface_hub", None)
        with pytest.raises(EmbeddingError):
            BgeM3Embedder().embed(["x"])
        assert os.environ["HF_HUB_OFFLINE"] == "1"

    assert {name: os.environ.get(name) for name in ENV_NAMES} == before


# Offline check after import


@pytest.mark.parametrize("flag", [False, None, "1", 1])
def test_refuses_when_the_hub_is_not_offline_after_import(flag: object) -> None:
    with pytest.raises(EmbeddingError, match="HF_HUB_OFFLINE"):
        _require_offline(flag)


def test_offline_refusal_says_the_hub_was_imported_too_early() -> None:
    with pytest.raises(EmbeddingError) as raised:
        _require_offline(False)

    assert "imported before" in str(raised.value)


def test_accepts_an_offline_hub() -> None:
    _require_offline(True)


def test_refuses_to_construct_the_model_when_the_hub_is_online(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # If the adapter constructed the model anyway, the stand-in's error would
    # surface instead, with a different message.
    loader = StubLoader(error=AssertionError("the model must not be constructed"))
    install_libs(monkeypatch, loader, offline=False)

    with pytest.raises(EmbeddingError, match="HF_HUB_OFFLINE"):
        BgeM3Embedder().embed(["x"])


# Load arguments


def test_load_arguments_pin_revision_and_keep_loading_safe() -> None:
    assert _load_kwargs() == {
        "revision": REVISION,
        "local_files_only": True,
        "trust_remote_code": False,
        "device": "cpu",
        "model_kwargs": {"use_kernels": False},
    }


def test_revision_is_the_one_recorded_in_adr_0002() -> None:
    assert REVISION in ADR.read_text(encoding="utf-8")


# Identity


def test_identity_is_the_pinned_model_and_revision() -> None:
    identity = BgeM3Embedder().identity

    assert identity.model == MODEL_ID
    assert identity.revision == REVISION


def test_reading_the_identity_does_not_load_the_model() -> None:
    embedder = BgeM3Embedder()

    identity = embedder.identity

    assert identity.model
    assert embedder._model is None


def test_identity_revision_is_the_one_the_model_loads_with(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    embedder = BgeM3Embedder()
    # The stand-in loads only the revision the identity names; like every stand-in
    # here it keeps no call record (acceptance 17).
    loader = StubLoader(cached_revision=embedder.identity.revision)
    install_libs(monkeypatch, loader, offline=True)

    assert embedder.embed(["x"]) == [tuple(unit_row())]


def test_loads_the_pinned_revision_from_the_local_cache(monkeypatch: pytest.MonkeyPatch) -> None:
    model = StubModel()
    install_libs(monkeypatch, StubLoader(model=model, cached_revision=REVISION), offline=True)

    assert _load() is model


def test_load_fails_for_a_revision_that_is_not_cached(monkeypatch: pytest.MonkeyPatch) -> None:
    install_libs(monkeypatch, StubLoader(cached_revision=REVISION), offline=True)

    with pytest.raises(EmbeddingError, match="cannot load bge-m3"):
        _load(revision="0" * 40)


def test_loads_the_model_once_per_instance(monkeypatch: pytest.MonkeyPatch) -> None:
    install_libs(monkeypatch, StubLoader(), offline=True)
    embedder = BgeM3Embedder()
    embedder.embed(["a"])

    monkeypatch.setitem(sys.modules, "sentence_transformers", None)
    monkeypatch.setitem(sys.modules, "huggingface_hub", None)

    # Still works: the loaded model is kept, nothing is loaded again.
    assert embedder.embed(["b"]) == [tuple(unit_row())]
    # A new instance has no model yet and must load its own.
    with pytest.raises(EmbeddingError, match="--group embedding"):
        BgeM3Embedder().embed(["c"])


# Load and encode failures never leak paths or exception text


def test_load_failure_names_the_error_class_and_nothing_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    secret = r"C:\Users\someone\.cache\huggingface\hub\models--BAAI--bge-m3"
    install_libs(monkeypatch, StubLoader(error=OSError(secret)), offline=True)

    with pytest.raises(EmbeddingError) as raised:
        BgeM3Embedder().embed(["x"])

    assert "OSError" in str(raised.value)
    assert "someone" not in str(raised.value)
    assert "cache" not in str(raised.value)
    assert raised.value.__suppress_context__


def test_import_failure_names_the_error_class_and_nothing_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    install_libs(monkeypatch, StubLoader(), offline=True)
    broken = types.ModuleType("sentence_transformers")

    def fail(name: str) -> object:
        raise OSError(r"C:\Users\someone\torch.dll")

    broken.__getattr__ = fail  # type: ignore[method-assign]
    monkeypatch.setitem(sys.modules, "sentence_transformers", broken)

    with pytest.raises(EmbeddingError) as raised:
        BgeM3Embedder().embed(["x"])

    assert "OSError" in str(raised.value)
    assert "someone" not in str(raised.value)
    assert raised.value.__suppress_context__


def test_encode_failure_names_the_error_class_and_nothing_else(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    model = StubModel(error=RuntimeError(r"C:\Users\someone\secret.bin"))
    install_libs(monkeypatch, StubLoader(model=model), offline=True)

    with pytest.raises(EmbeddingError) as raised:
        BgeM3Embedder().embed(["x"])

    assert "RuntimeError" in str(raised.value)
    assert "someone" not in str(raised.value)
    assert raised.value.__suppress_context__


# Conversion and the checks on what the model returned


def test_returns_unit_length_tuples_because_it_asks_the_model_to_normalize(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    install_libs(monkeypatch, StubLoader(), offline=True)

    vectors = BgeM3Embedder().embed(["a", "b"])

    assert vectors == [tuple(unit_row()), tuple(unit_row())]
    assert all(isinstance(v, tuple) for v in vectors)


def test_refuses_a_vector_the_model_returns_with_the_wrong_length(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    model = StubModel(rows=[unit_row()[:-1]])
    install_libs(monkeypatch, StubLoader(model=model), offline=True)

    with pytest.raises(EmbeddingError):
        BgeM3Embedder().embed(["x"])


def test_refuses_a_vector_the_model_returns_that_is_not_unit_length(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    model = StubModel(rows=[row_with_norm(1.0 + EMBEDDING_NORM_TOLERANCE * 10)])
    install_libs(monkeypatch, StubLoader(model=model), offline=True)

    with pytest.raises(EmbeddingError, match="unit length"):
        BgeM3Embedder().embed(["x"])


def test_validated_returns_tuples_in_order() -> None:
    first, second = unit_row(), unit_row()
    second[0], second[1] = 0.0, 1.0

    assert _validated([first, second], 2) == [tuple(first), tuple(second)]


def test_validated_refuses_a_wrong_number_of_rows() -> None:
    with pytest.raises(EmbeddingError):
        _validated([unit_row()], 2)


def test_validated_refuses_a_wrong_dimension() -> None:
    with pytest.raises(EmbeddingError):
        _validated([unit_row()[:-1]], 1)


@pytest.mark.parametrize("bad", [math.nan, math.inf, -math.inf])
def test_validated_refuses_a_component_that_is_not_finite(bad: float) -> None:
    row = unit_row()
    row[5] = bad

    with pytest.raises(EmbeddingError):
        _validated([row], 1)


def test_validated_accepts_a_norm_inside_the_tolerance() -> None:
    inside = 1.0 + EMBEDDING_NORM_TOLERANCE / 10

    assert len(_validated([row_with_norm(inside)], 1)) == 1


def test_validated_refuses_a_norm_outside_the_tolerance() -> None:
    outside = 1.0 + EMBEDDING_NORM_TOLERANCE * 10

    with pytest.raises(EmbeddingError):
        _validated([row_with_norm(outside)], 1)
