"""The JSON and Markdown report of one judged answer run (spec.md FR-8).

The report holds counts, ratios and ids, never the text of an answer or of a claim.
"""

import json
from collections.abc import Sequence
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from statistics import fmean
from typing import Any

from exegesis.evaluation.answer_eval import (
    ANSWERED,
    ERROR,
    PROVIDER_REFUSAL,
    REFUSED,
    UNVERIFIED,
    Price,
    dev_questions,
)
from exegesis.evaluation.gold_set import GoldItem
from exegesis.evaluation.report import write_pair
from exegesis.evaluation.run_store import AnswerRecord, JudgementRecord, Manifest
from exegesis.generation.citations import CitationValidator
from exegesis.generation.models import Passage
from exegesis.generation.parse import ReplyParseError, parse_model_reply

_NOT_RUN = "not_run"
_REFUSALS = ("low_retrieval", "no_source")
_OUTCOMES = (ANSWERED, *_REFUSALS, UNVERIFIED, PROVIDER_REFUSAL, ERROR, _NOT_RUN)
_NOTE = (
    "n={n} (cevaplanabilir {answerable}, cevaplanamaz {unanswerable}) küçük bir örneklemdir. "
    "Üretim deterministik değildir ve bu tek koşudur. Faithfulness bir LLM değerlendiricinin "
    "kararıdır. Maliyet yalnız bildirilen token sayısından tahmin edilir."
)
_PENDING = "karar bekliyor (provider_refusal var)"


def build_answer_report(
    manifest: Manifest,
    items: Sequence[GoldItem],
    answers: Sequence[AnswerRecord],
    judgements: Sequence[JudgementRecord],
    price: Price,
    *,
    commit: str,
    created_at: datetime,
) -> dict[str, Any]:
    """Combine a run's records with the gold set. Later lines of a question win.

    An ``error`` or unrun question stays in the denominators. The refusal rates
    are ``None`` while the provider declined any question: how that counts is not
    decided yet. A judged answer without a claim is left out of faithfulness.
    """
    questions = dev_questions(items)
    latest = {record.id: record for record in answers}
    verdicts = {j.id: j for j in judgements if j.error_kind is None}
    rows = [_row(item, latest.get(item.id), verdicts.get(item.id)) for item in questions]
    answerable = [row for row in rows if row["answerable"]]
    unanswerable = [row for row in rows if not row["answerable"]]
    outcomes = {"answerable": _count(answerable), "unanswerable": _count(unanswerable)}
    unjudged = [r["id"] for r in rows if r["outcome"] == ANSWERED and r["id"] not in verdicts]
    unfinished = any(r["outcome"] in (ERROR, _NOT_RUN) for r in rows)
    declined = any(r["outcome"] == PROVIDER_REFUSAL for r in rows)
    return {
        "status": "eksik" if unjudged or unfinished else "tam",
        "created_at": created_at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "commit": commit,
        "run": asdict(manifest),
        "judge": asdict(judgements[0].identity) if judgements else None,
        "answerable_count": len(answerable),
        "unanswerable_count": len(unanswerable),
        "outcomes": outcomes,
        "correct_refusal_rate": _refusal_rate(unanswerable, declined),
        "false_refusal_rate": _refusal_rate(answerable, declined),
        **_citation_accuracy(answerable),
        **_faithfulness(rows, verdicts),
        "unjudged": unjudged,
        "regeneration": _regeneration(questions, latest),
        "generation": _generation(answers, price),
        "judging": {
            "calls": len(judgements),
            "input_tokens": sum(j.input_tokens for j in judgements),
            "output_tokens": sum(j.output_tokens for j in judgements),
            "seconds": sum(j.seconds for j in judgements),
        },
        "questions": [
            {key: value for key, value in row.items() if not key.startswith("_")} for row in rows
        ],
        "note": _NOTE.format(
            n=len(rows), answerable=len(answerable), unanswerable=len(unanswerable)
        ),
    }


def _row(
    item: GoldItem, record: AnswerRecord | None, verdict: JudgementRecord | None
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "id": item.id,
        "answerable": item.answerable,
        "outcome": _NOT_RUN,
        "attempts": 0,
        "citation_accuracy": None,
        "faithfulness": None,
        "_cited": (0, 0),
    }
    if record is None:
        return row
    row["attempts"] = record.attempt
    row["outcome"] = record.refusal_reason if record.status == REFUSED else record.status
    if record.status == ANSWERED and item.answerable and record.citations:
        expected = {(a.kanun_no, a.madde_no) for a in item.expected}
        matched = sum((c.kanun_no, c.madde_no) in expected for c in record.citations)
        row["_cited"] = (matched, len(record.citations))
        row["citation_accuracy"] = matched / len(record.citations)
    if record.status == ANSWERED and verdict is not None and verdict.claims:
        supported = sum(claim.supported for claim in verdict.claims)
        row["faithfulness"] = supported / len(verdict.claims)
    return row


def _count(rows: Sequence[dict[str, Any]]) -> dict[str, int]:
    return {name: sum(row["outcome"] == name for row in rows) for name in _OUTCOMES}


def _refusal_rate(rows: Sequence[dict[str, Any]], declined: bool) -> float | None:
    if declined or not rows:
        return None
    return sum(row["outcome"] in _REFUSALS for row in rows) / len(rows)


def _mean(values: Sequence[float]) -> float | None:
    return fmean(values) if values else None


def _citation_accuracy(rows: Sequence[dict[str, Any]]) -> dict[str, Any]:
    matched = sum(row["_cited"][0] for row in rows)
    total = sum(row["_cited"][1] for row in rows)
    shares = [r["citation_accuracy"] for r in rows if r["citation_accuracy"] is not None]
    return {
        "citation_accuracy_mean": _mean(shares),
        "citation_accuracy_pooled": matched / total if total else None,
        "citations_expected": matched,
        "citations_total": total,
    }


def _faithfulness(
    rows: Sequence[dict[str, Any]], verdicts: dict[str, JudgementRecord]
) -> dict[str, Any]:
    judged = [verdicts[r["id"]] for r in rows if r["outcome"] == ANSWERED and r["id"] in verdicts]
    claims = [claim for verdict in judged for claim in verdict.claims]
    supported = sum(claim.supported for claim in claims)
    return {
        "faithfulness_mean": _mean(
            [r["faithfulness"] for r in rows if r["faithfulness"] is not None]
        ),
        "faithfulness_pooled": supported / len(claims) if claims else None,
        "judged_answers": len(judged),
        "empty_claim_lists": sum(not verdict.claims for verdict in judged),
        "claims": len(claims),
        "supported_claims": supported,
    }


def _regeneration(questions: Sequence[GoldItem], latest: dict[str, AnswerRecord]) -> dict[str, Any]:
    records = [latest[item.id] for item in questions if item.id in latest]
    dropped = {record.id: labels for record in records if (labels := _dropped_labels(record))}
    return {
        "asked_twice": sum(record.calls > 1 for record in records),
        "recovered": sum(record.calls > 1 and record.status == ANSWERED for record in records),
        "dropped_labels": dropped,
    }


def _dropped_labels(record: AnswerRecord) -> list[str]:
    """Cited articles that were not among the retrieved ones, over both replies."""
    passages = [
        Passage(ref.kanun_no, tuple((ref.kanun_no, m) for m in ref.madde_nolar), "")
        for ref in record.passages
    ]
    labels: dict[str, None] = {}
    for raw in record.raw_replies:
        try:
            reply = parse_model_reply(raw)
        except ReplyParseError:
            continue
        if reply.no_source:
            continue
        for article in CitationValidator().validate(reply.citations, passages).unmatched:
            labels[f"{article.kanun_no}/{article.madde_no}"] = None
    return list(labels)


def _generation(answers: Sequence[AnswerRecord], price: Price) -> dict[str, Any]:
    input_tokens = sum(record.input_tokens for record in answers)
    output_tokens = sum(record.output_tokens for record in answers)
    return {
        "calls": sum(record.calls for record in answers),
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "estimated_cost_usd": price.cost(input_tokens, output_tokens),
        "seconds": sum(record.seconds for record in answers),
    }


def _ratio(value: float | None, missing: str = "yok") -> str:
    return missing if value is None else f"{value:.4f}"


def render_answer_markdown(report: dict[str, Any]) -> str:
    run, judge = report["run"], report["judge"]
    declined = any(o[PROVIDER_REFUSAL] for o in report["outcomes"].values())
    missing = _PENDING if declined else "yok"
    lines = [
        f"# Answer eval: {run['config']} ({run['split']})",
        "",
        f"- status: {report['status']}",
        f"- faithfulness (soru ortalaması): {_ratio(report['faithfulness_mean'])}",
        f"- faithfulness (iddia oranı): {_ratio(report['faithfulness_pooled'])} "
        f"({report['supported_claims']}/{report['claims']})",
        f"- judged_answers: {report['judged_answers']}",
        f"- empty_claim_lists: {report['empty_claim_lists']}",
        f"- unjudged: {len(report['unjudged'])}",
        f"- correct_refusal_rate: {_ratio(report['correct_refusal_rate'], missing)}",
        f"- false_refusal_rate: {_ratio(report['false_refusal_rate'], missing)}",
        f"- citation_accuracy (soru ortalaması): {_ratio(report['citation_accuracy_mean'])}",
        f"- citation_accuracy (toplam): {_ratio(report['citation_accuracy_pooled'])} "
        f"({report['citations_expected']}/{report['citations_total']})",
        f"- asked_twice: {report['regeneration']['asked_twice']}",
        f"- recovered: {report['regeneration']['recovered']}",
        "",
        "| outcome | answerable | unanswerable |",
        "| --- | --- | --- |",
        *(
            f"| {name} | {report['outcomes']['answerable'][name]} "
            f"| {report['outcomes']['unanswerable'][name]} |"
            for name in _OUTCOMES
        ),
        "",
        f"- generation_calls: {report['generation']['calls']}",
        f"- generation_tokens: {report['generation']['input_tokens']} in, "
        f"{report['generation']['output_tokens']} out",
        f"- generation_estimated_cost_usd: {report['generation']['estimated_cost_usd']:.6f}",
        f"- generation_seconds: {report['generation']['seconds']:.1f}",
        f"- judge_calls: {report['judging']['calls']}",
        f"- judge_tokens: {report['judging']['input_tokens']} in, "
        f"{report['judging']['output_tokens']} out",
        f"- judge_seconds: {report['judging']['seconds']:.1f}",
        "",
        f"- llm_model: {run['llm_model']}",
        f"- llm_prompt_sha256: {run['llm_prompt_sha256']}",
        f"- judge_model: {'yok' if judge is None else judge['model']}",
        f"- judge_prompt_sha256: {'yok' if judge is None else judge['prompt_sha256']}",
        f"- k: {run['k']}",
        f"- min_top_score: {run['min_top_score']}",
        f"- embedding_model: {run['embedding_model']}",
        f"- embedding_revision: {run['embedding_revision']}",
        f"- gold_set_sha256: {run['gold_set_sha256']}",
        f"- run_commit: {run['commit']}",
        f"- commit: {report['commit']}",
        f"- created_at: {report['created_at']}",
        "",
        "## Dürüstlük notu",
        "",
        report["note"],
        "",
    ]
    return "\n".join(lines)


def write_answer_report(report: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    """Write ``answers-<config>-<split>-<time>-<commit>.{json,md}``, never over a file."""
    run = report["run"]
    timestamp = report["created_at"].replace("-", "").replace(":", "")
    stem = f"answers-{run['config']}-{run['split']}-{timestamp}-{report['commit'][:7]}"
    text = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    return write_pair(out_dir, stem, text, render_answer_markdown(report))
