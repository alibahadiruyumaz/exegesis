"""``eval/frozen.json``: written once, read strictly, compared field by field."""

import json
from dataclasses import fields, replace
from pathlib import Path
from typing import Any

import pytest
from run_records import IDENTITY

from exegesis.evaluation.frozen import Frozen, check_frozen, load_frozen, write_frozen
from exegesis.evaluation.run_store import RunError


def frozen(**changes: Any) -> Frozen:
    values: dict[str, Any] = {
        "min_top_score": 0.46,
        "k": 5,
        "retrieval_configs": ("fixed", "article", "hybrid"),
        "answer_config": "article",
        "gold_set_sha256": "c" * 64,
        "embedding_model": "fake-hash-embedder",
        "embedding_revision": "1",
        "llm_model": "answer-model",
        "llm_settings": {"max_tokens": 4096},
        "llm_prompt_sha256": "e" * 64,
        "judge": IDENTITY,
        "article_chunk_sets": {"4857": "1" * 64},
        "fixed_chunk_sets": {"4857": "2" * 64},
        "src_tree": "d" * 40,
        "uv_lock_blob": "b" * 40,
        "created_at": "2026-12-26T10:00:00Z",
    }
    return Frozen(**(values | changes))


CHANGED: dict[str, Any] = {
    "min_top_score": 0.47,
    "k": 6,
    "retrieval_configs": ("article",),
    "answer_config": "fixed",
    "gold_set_sha256": "0" * 64,
    "embedding_model": "other",
    "embedding_revision": "2",
    "llm_model": "other",
    "llm_settings": {"max_tokens": 1},
    "llm_prompt_sha256": "0" * 64,
    "judge": replace(IDENTITY, model="other"),
    "article_chunk_sets": {"4857": "0" * 64},
    "fixed_chunk_sets": {},
    "src_tree": "0" * 40,
    "uv_lock_blob": "0" * 40,
}


def test_every_field_but_the_time_is_compared() -> None:
    assert set(CHANGED) == {field.name for field in fields(Frozen)} - {"created_at"}


@pytest.mark.parametrize("name", CHANGED)
def test_refuses_when_a_frozen_setting_differs(name: str) -> None:
    with pytest.raises(RunError, match=f"{name} differs"):
        check_frozen(frozen(), frozen(**{name: CHANGED[name]}))


def test_accepts_the_same_settings_frozen_at_another_time() -> None:
    check_frozen(frozen(), frozen(created_at="2027-01-01T00:00:00Z"))


def test_reads_back_what_was_written_and_never_overwrites(tmp_path: Path) -> None:
    path = tmp_path / "eval" / "frozen.json"

    write_frozen(path, frozen())

    assert load_frozen(path) == frozen()
    before = path.read_bytes()
    with pytest.raises(RunError, match="frozen.json"):
        write_frozen(path, frozen(k=9))
    assert path.read_bytes() == before


@pytest.mark.parametrize("broken", ["missing", "not-json", "extra-field", "lacking", "wrong-type"])
def test_refuses_a_file_that_is_not_a_frozen_configuration(tmp_path: Path, broken: str) -> None:
    path = tmp_path / "frozen.json"
    if broken != "missing":
        write_frozen(path, frozen())
        document = json.loads(path.read_text(encoding="utf-8"))
        if broken == "extra-field":
            document["note"] = "x"
        elif broken == "lacking":
            del document["src_tree"]
        elif broken == "wrong-type":
            document["k"] = "5"
        text = "{" if broken == "not-json" else json.dumps(document)
        path.write_text(text, encoding="utf-8")

    with pytest.raises(RunError, match="frozen.json"):
        load_frozen(path)
