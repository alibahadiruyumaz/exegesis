"""Real-model tests for the bge-m3 adapter (ADR-0002). Run with ``make test-model``.

Needs the ``embedding`` group and the local model files. They use the
``bge_m3_embedder`` session fixture (tests/conftest.py), which makes the adapter
the first importer of ``huggingface_hub``; the library is therefore imported only
inside test bodies.
"""

from pathlib import Path

import pytest

from exegesis.infrastructure.bge_m3 import MODEL_ID, REVISION, BgeM3Embedder, _load
from exegesis.ingestion.ports import EmbeddingError

pytestmark = pytest.mark.model

NOT_A_REVISION = "0" * 40


def test_cached_snapshot_is_the_pinned_revision(bge_m3_embedder: BgeM3Embedder) -> None:
    from huggingface_hub import try_to_load_from_cache

    # Not snapshot_download(local_files_only=True): it raises IncompleteSnapshotError
    # because only 10 of the repo's files were downloaded on purpose (ADR-0002).
    config = try_to_load_from_cache(MODEL_ID, "sentence_bert_config.json", revision=REVISION)

    assert isinstance(config, str)
    assert Path(config).parent.name == REVISION


def test_load_fails_for_a_revision_that_is_not_cached(bge_m3_embedder: BgeM3Embedder) -> None:
    with pytest.raises(EmbeddingError) as raised:
        _load(revision=NOT_A_REVISION)

    # Not the "hub is online" refusal: that would pass for the wrong reason.
    assert "HF_HUB_OFFLINE" not in str(raised.value)
    assert "cannot load bge-m3" in str(raised.value)


def test_returns_python_floats_not_numpy_scalars(bge_m3_embedder: BgeM3Embedder) -> None:
    vectors = bge_m3_embedder.embed(["yıllık ücretli izin"])

    assert all(type(x) is float for v in vectors for x in v)
    assert all(isinstance(v, tuple) for v in vectors)
