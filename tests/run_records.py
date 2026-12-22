"""Builders of answer-run records for tests; no ``test_`` functions here."""

from typing import Any

from exegesis.evaluation.judge import Claim
from exegesis.evaluation.run_store import (
    AnswerRecord,
    ArticleRef,
    JudgeIdentity,
    JudgementRecord,
    Manifest,
    PassageRef,
)

IDENTITY = JudgeIdentity("judge-model", {"thinking_level": "LOW"}, "b" * 64)


def manifest(**changes: Any) -> Manifest:
    values: dict[str, Any] = {
        "split": "dev",
        "config": "article",
        "k": 5,
        "min_top_score": 0.25,
        "gold_set_sha256": "c" * 64,
        "commit": "a" * 40,
        "src_tree": "d" * 40,
        "embedding_model": "fake-hash-embedder",
        "embedding_revision": "1",
        "llm_model": "answer-model",
        "llm_settings": {"max_tokens": 4096, "effort": "low"},
        "llm_prompt_sha256": "e" * 64,
        "created_at": "2026-12-22T10:00:00Z",
    }
    return Manifest(**(values | changes))


def passage_ref(sira: int = 0, madde_no: str = "1", text_sha256: str = "f" * 64) -> PassageRef:
    return PassageRef(4857, sira, (madde_no,), 0.75, text_sha256)


def answer_record(item_id: str, **changes: Any) -> AnswerRecord:
    values: dict[str, Any] = {
        "id": item_id,
        "attempt": 1,
        "status": "answered",
        "refusal_reason": None,
        "answer": "Cevap.",
        "citations": (ArticleRef(4857, "1"),),
        "raw_replies": ("{}",),
        "passages": (passage_ref(),),
        "input_tokens": 100,
        "output_tokens": 20,
        "calls": 1,
        "seconds": 1.5,
        "error_kind": None,
    }
    return AnswerRecord(**(values | changes))


def judgement_record(item_id: str, **changes: Any) -> JudgementRecord:
    values: dict[str, Any] = {
        "id": item_id,
        "attempt": 1,
        "claims": (Claim("iddia", True),),
        "identity": IDENTITY,
        "input_tokens": 50,
        "output_tokens": 10,
        "seconds": 0.5,
        "error_kind": None,
    }
    return JudgementRecord(**(values | changes))
