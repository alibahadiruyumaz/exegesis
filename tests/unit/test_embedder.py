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

from exegesis.ingestion.ports import EMBEDDING_DIMENSION, Embedder

# Leaves room for float32 output; the real deviation is measured in the adapter step.
NORM_TOLERANCE = 1e-5
TESTS_DIR = Path(__file__).resolve().parents[1]
SCHEMA = Path(__file__).resolve().parents[2] / "src" / "exegesis" / "infrastructure" / "schema.sql"

TEXTS = ["yıllık ücretli izin", "kişisel verilerin işlenmesi", "cayma hakkı"]


@pytest.fixture
def embedder() -> Embedder:
    return FakeEmbedder()


def norm(vector: Sequence[float]) -> float:
    return math.sqrt(sum(x * x for x in vector))


def dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


# Contract: what every Embedder must satisfy (the bge-m3 adapter will join these).


def test_returns_one_vector_per_text_in_input_order(embedder: Embedder) -> None:
    expected = [embedder.embed([text])[0] for text in TEXTS]

    assert len(set(expected)) == len(TEXTS)
    assert embedder.embed(TEXTS) == expected


def test_returns_no_vectors_for_no_texts(embedder: Embedder) -> None:
    assert embedder.embed([]) == []


def test_every_vector_has_the_schema_dimension(embedder: Embedder) -> None:
    assert [len(v) for v in embedder.embed(TEXTS)] == [EMBEDDING_DIMENSION] * len(TEXTS)


def test_dimension_matches_the_schema_column() -> None:
    assert re.search(rf"\bvector\({EMBEDDING_DIMENSION}\)", SCHEMA.read_text(encoding="utf-8"))


def test_every_vector_has_unit_length(embedder: Embedder) -> None:
    for vector in embedder.embed(TEXTS):
        assert math.isclose(norm(vector), 1.0, abs_tol=NORM_TOLERANCE)


def test_every_component_is_finite(embedder: Embedder) -> None:
    assert all(math.isfinite(x) for v in embedder.embed(TEXTS) for x in v)


def test_same_text_gives_the_same_vector_on_every_call(embedder: Embedder) -> None:
    assert embedder.embed(TEXTS) == embedder.embed(TEXTS)


def test_vector_does_not_depend_on_other_texts_in_the_batch(embedder: Embedder) -> None:
    alone = embedder.embed([TEXTS[0]])[0]

    assert embedder.embed([TEXTS[0], TEXTS[1]])[0] == alone
    assert embedder.embed([TEXTS[2], TEXTS[0]])[1] == alone


def test_whitespace_only_text_still_gives_a_unit_vector(embedder: Embedder) -> None:
    for vector in embedder.embed(["", "   \n\t"]):
        assert all(math.isfinite(x) for x in vector)
        assert math.isclose(norm(vector), 1.0, abs_tol=NORM_TOLERANCE)


# FakeEmbedder specifics: it must be deterministic and carry a little meaning.


def test_different_texts_give_different_vectors(embedder: Embedder) -> None:
    first, second = embedder.embed(["işçi", "işveren"])

    assert first != second


def test_texts_sharing_words_are_closer_than_unrelated_texts(embedder: Embedder) -> None:
    question, related, unrelated = embedder.embed(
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
