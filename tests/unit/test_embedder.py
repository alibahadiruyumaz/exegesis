import json
import math
import os
import re
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

import pytest
from fake_embedder import FakeEmbedder

from exegesis.ingestion.ports import EMBEDDING_DIMENSION, EMBEDDING_NORM_TOLERANCE, Embedder

TESTS_DIR = Path(__file__).resolve().parents[1]
SCHEMA = Path(__file__).resolve().parents[2] / "src" / "exegesis" / "infrastructure" / "schema.sql"

TEXTS = ["yıllık ücretli izin", "kişisel verilerin işlenmesi", "cayma hakkı"]

# Largest allowed per-component absolute difference between a text embedded alone
# and the same text embedded in a list.
# Measurement: bge-m3 on CPU, 15 question-chunk pairs and a 30-text mixed list with
# batch sizes 1, 8, 16 and 32 (padding between texts of different length): the
# largest difference was 6.53e-7 (ADR-0002, "Adaptör ölçümleri"); 0 at batch 1.
# Margin: the ADR proposed 6.53e-6 (10 times the measurement). 1e-5 is 15 times the
# measurement and 1.5 times the ADR value: room for another machine or torch
# version. A reversed-output mutant gave a largest component difference of
# 0.10-0.12 (a 3-text list and a 2-text pair, one run); no general size is claimed.
# Limit: the adapter's default batch size is 1, where the measured difference is 0,
# so with the default these tests check exact agreement and this tolerance is
# not exercised. Nothing guards the value itself against being loosened.
BATCH_TOLERANCE = 1e-5


@pytest.fixture(
    params=["fake", pytest.param("bge-m3", marks=pytest.mark.model)],
)
def embedder(request: pytest.FixtureRequest) -> Embedder:
    """Every contract test runs against the fake and, under ``make test-model``, bge-m3."""
    if request.param == "bge-m3":
        embedder: Embedder = request.getfixturevalue("bge_m3_embedder")
        return embedder
    return FakeEmbedder()


def norm(vector: Sequence[float]) -> float:
    return math.sqrt(sum(x * x for x in vector))


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def assert_vectors_agree(
    actual: Sequence[Sequence[float]], expected: Sequence[Sequence[float]]
) -> None:
    """Same vectors in the same order, up to BATCH_TOLERANCE per component."""
    assert len(actual) == len(expected)
    worst = max(
        (
            abs(a - e)
            for va, ve in zip(actual, expected, strict=True)
            for a, e in zip(va, ve, strict=True)
        ),
        default=0.0,
    )
    assert worst <= BATCH_TOLERANCE, f"largest component difference {worst:.3e}"


# Contract: what every Embedder must satisfy; runs against the fake and bge-m3.


def test_returns_one_vector_per_text_in_input_order(embedder: Embedder) -> None:
    expected = [embedder.embed([text])[0] for text in TEXTS]

    assert len(set(expected)) == len(TEXTS)
    assert_vectors_agree(embedder.embed(TEXTS), expected)


def test_returns_no_vectors_for_no_texts(embedder: Embedder) -> None:
    assert embedder.embed([]) == []


def test_every_vector_has_the_schema_dimension(embedder: Embedder) -> None:
    assert [len(v) for v in embedder.embed(TEXTS)] == [EMBEDDING_DIMENSION] * len(TEXTS)


def test_dimension_matches_the_schema_column() -> None:
    # Two embedding columns (chunks and chunks_fixed): every vector(n) must match.
    declared = re.findall(r"\bvector\((\d+)\)", SCHEMA.read_text(encoding="utf-8"))
    assert declared == [str(EMBEDDING_DIMENSION)] * 2


def test_every_vector_has_unit_length(embedder: Embedder) -> None:
    for vector in embedder.embed(TEXTS):
        assert math.isclose(norm(vector), 1.0, abs_tol=EMBEDDING_NORM_TOLERANCE)


def test_every_component_is_finite(embedder: Embedder) -> None:
    assert all(math.isfinite(x) for v in embedder.embed(TEXTS) for x in v)


def test_same_text_gives_the_same_vector_on_every_call(embedder: Embedder) -> None:
    assert embedder.embed(TEXTS) == embedder.embed(TEXTS)


def test_vector_does_not_depend_on_other_texts_in_the_batch(embedder: Embedder) -> None:
    alone = embedder.embed([TEXTS[0]])[0]

    assert_vectors_agree([embedder.embed([TEXTS[0], TEXTS[1]])[0]], [alone])
    assert_vectors_agree([embedder.embed([TEXTS[2], TEXTS[0]])[1]], [alone])


def test_whitespace_only_text_still_gives_a_unit_vector(embedder: Embedder) -> None:
    for vector in embedder.embed(["", "   \n\t"]):
        assert all(math.isfinite(x) for x in vector)
        assert math.isclose(norm(vector), 1.0, abs_tol=EMBEDDING_NORM_TOLERANCE)


# FakeEmbedder specifics: it must be deterministic and carry a little meaning.


def test_different_texts_give_different_vectors() -> None:
    first, second = FakeEmbedder().embed(["işçi", "işveren"])

    assert first != second


def test_texts_sharing_words_are_closer_than_unrelated_texts() -> None:
    question, related, unrelated = FakeEmbedder().embed(
        ["yıllık izin hakkı", "yıllık izin süresi", "veri sorumlusu"]
    )

    assert dot(question, related) > dot(question, unrelated)


def test_vector_is_the_same_in_a_process_with_another_hash_seed() -> None:
    script = (
        "import json, sys\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "from fake_embedder import FakeEmbedder\n"
        "print(json.dumps(FakeEmbedder().embed(['yıllık ücretli izin'])[0]))\n"
    )

    def run(seed: str) -> list[float]:
        env = {**os.environ, "PYTHONHASHSEED": seed}
        done = subprocess.run(
            [sys.executable, "-c", script, str(TESTS_DIR)],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        return list(json.loads(done.stdout))

    here = list(FakeEmbedder().embed(["yıllık ücretli izin"])[0])

    assert run("1") == here
    assert run("2") == here
