"""The counting rules of the answer report, on records written by hand."""

import json
from dataclasses import replace
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pytest
from run_records import answer_record, judgement_record, manifest, passage_ref

from exegesis.evaluation.answer_eval import Price
from exegesis.evaluation.answer_report import (
    build_answer_report,
    render_answer_markdown,
    write_answer_report,
)
from exegesis.evaluation.gold_set import ExpectedArticle, GoldItem, Split, Status, Verification
from exegesis.evaluation.judge import Claim
from exegesis.evaluation.report import ReportError
from exegesis.evaluation.run_store import AnswerRecord, ArticleRef, JudgementRecord

NOW = datetime(2026, 12, 22, 12, 0, 5, tzinfo=UTC)
YES, NO = Claim("dogru", True), Claim("yanlis", False)


def item(item_id: str, answerable: bool = True) -> GoldItem:
    return GoldItem(
        id=item_id,
        question="soru",
        split=Split.DEV,
        answerable=answerable,
        expected=(ExpectedArticle(4857, "1", None),) if answerable else (),
        reference_answer="referans" if answerable else None,
        verification=Verification(Status.VERIFIED, "Ali", date(2026, 12, 8), None),
        batch="t",
    )


def refused(item_id: str, reason: str = "no_source") -> AnswerRecord:
    return answer_record(item_id, status="refused", refusal_reason=reason, citations=())


def report(
    items: list[GoldItem],
    answers: list[AnswerRecord],
    judgements: list[JudgementRecord] | None = None,
) -> dict[str, Any]:
    return build_answer_report(
        manifest(),
        items,
        answers,
        judgements or [],
        Price(0.10, 0.50),
        commit="a" * 40,
        created_at=NOW,
    )


def test_faithfulness_is_the_mean_over_questions_with_the_pooled_share_beside_it() -> None:
    result = report(
        [item("q001"), item("q002")],
        [answer_record("q001"), answer_record("q002")],
        [
            judgement_record("q001", claims=(YES,)),
            judgement_record("q002", claims=(YES, NO, NO, NO)),
        ],
    )

    assert result["faithfulness_mean"] == pytest.approx((1 + 0.25) / 2)
    assert result["faithfulness_pooled"] == pytest.approx(2 / 5)
    assert result["status"] == "tam"


def test_an_empty_claim_list_is_counted_and_left_out_of_the_mean() -> None:
    result = report(
        [item("q001"), item("q002")],
        [answer_record("q001"), answer_record("q002")],
        [judgement_record("q001", claims=(NO,)), judgement_record("q002", claims=())],
    )

    assert (result["faithfulness_mean"], result["empty_claim_lists"]) == (0.0, 1)
    assert result["judged_answers"] == 2


@pytest.mark.parametrize(
    "judgements",
    [[], [judgement_record("q001", claims=(), error_kind="parse_error")]],
    ids=["not-judged", "failed"],
)
def test_an_answer_without_a_verdict_makes_the_report_incomplete(
    judgements: list[JudgementRecord],
) -> None:
    result = report([item("q001")], [answer_record("q001")], judgements)

    assert (result["status"], result["unjudged"]) == ("eksik", ["q001"])
    assert result["faithfulness_mean"] is None


@pytest.mark.parametrize(
    ("records", "outcome"),
    [([answer_record("q001", status="error", citations=())], "error"), ([], "not_run")],
)
def test_an_unfinished_question_stays_in_the_denominator(
    records: list[AnswerRecord], outcome: str
) -> None:
    result = report(
        [item("q001", answerable=False), item("q002", answerable=False)],
        [*records, refused("q002")],
    )

    assert result["outcomes"]["unanswerable"][outcome] == 1
    assert result["correct_refusal_rate"] == 0.5
    assert result["status"] == "eksik"


def test_unverified_is_not_a_refusal_on_either_side() -> None:
    result = report(
        [item("q001"), item("q002"), item("q003", False), item("q004", False)],
        [
            answer_record("q001", status="unverified", citations=()),
            refused("q002", "low_retrieval"),
            answer_record("q003", status="unverified", citations=()),
            refused("q004"),
        ],
    )

    assert (result["correct_refusal_rate"], result["false_refusal_rate"]) == (0.5, 0.5)
    assert result["outcomes"]["answerable"]["unverified"] == 1
    assert result["outcomes"]["unanswerable"]["unverified"] == 1


def test_a_provider_refusal_is_no_refusal_and_is_counted_beside_each_rate() -> None:
    def declined(item_id: str) -> AnswerRecord:
        return answer_record(item_id, status="provider_refusal", citations=())

    result = report(
        [item("q001"), item("q002"), *(item(i, False) for i in ("q003", "q004", "q005"))],
        [declined("q001"), refused("q002"), declined("q003"), declined("q004"), refused("q005")],
    )

    assert result["correct_refusal_rate"] == pytest.approx(1 / 3)
    assert result["false_refusal_rate"] == 0.5
    assert result["status"] == "tam"
    markdown = render_answer_markdown(result)
    assert "- correct_refusal_rate: 0.3333 (provider_refusal: 2)\n" in markdown
    assert "- false_refusal_rate: 0.5000 (provider_refusal: 1)\n" in markdown


def test_citation_accuracy_counts_answered_answerable_questions_only() -> None:
    two = (ArticleRef(4857, "1"), ArticleRef(4857, "2"), ArticleRef(4857, "3"))
    result = report(
        [item("q001"), item("q002"), item("q003", False)],
        [answer_record("q001"), answer_record("q002", citations=two), answer_record("q003")],
    )

    assert result["citation_accuracy_mean"] == pytest.approx((1 + 1 / 3) / 2)
    assert result["citation_accuracy_pooled"] == pytest.approx(2 / 4)


def test_lists_the_labels_dropped_before_a_second_reply_recovered() -> None:
    def reply(madde_no: str) -> str:
        return json.dumps(
            {
                "answer": "Cevap.",
                "citations": [{"kanun_no": 4857, "madde_no": madde_no}],
                "no_source": False,
            }
        )

    record = answer_record(
        "q001", calls=2, raw_replies=(reply("9"), reply("1")), passages=(passage_ref(),)
    )

    result = report([item("q001")], [record], [judgement_record("q001")])

    assert result["regeneration"] == {
        "asked_twice": 1,
        "recovered": 1,
        "dropped_labels": {"q001": ["4857/9"]},
    }


def test_adds_up_every_attempt_for_calls_tokens_cost_and_time() -> None:
    first = answer_record("q001", status="error", citations=(), calls=2, input_tokens=1_000_000)
    second = answer_record("q001", attempt=2, input_tokens=0, output_tokens=1_000_000)

    result = report([item("q001")], [first, second], [judgement_record("q001")])

    assert result["generation"] == {
        "calls": 3,
        "input_tokens": 1_000_000,
        "output_tokens": 1_000_020,
        "estimated_cost_usd": pytest.approx(0.10 + 0.500010),
        "seconds": 3.0,
    }
    assert result["questions"][0]["attempts"] == 2
    assert result["outcomes"]["answerable"]["answered"] == 1


def test_carries_no_answer_or_claim_text(tmp_path: Path) -> None:
    result = report(
        [item("q001")],
        [answer_record("q001", answer="CEVAP-METNI")],
        [judgement_record("q001", claims=(Claim("IDDIA-METNI", True),))],
    )

    paths = write_answer_report(result, tmp_path)

    assert [path.name for path in paths] == [
        "answers-article-dev-20261222T120005Z-aaaaaaa.json",
        "answers-article-dev-20261222T120005Z-aaaaaaa.md",
    ]
    for path in paths:
        text = path.read_text(encoding="utf-8")
        assert "CEVAP-METNI" not in text and "IDDIA-METNI" not in text
    with pytest.raises(ReportError):
        write_answer_report(result, tmp_path)


def test_a_test_run_is_reported_over_the_test_questions() -> None:
    result = build_answer_report(
        manifest(split="test"),
        [item("q001"), replace(item("q002"), split=Split.TEST)],
        [answer_record("q001"), answer_record("q002")],
        [judgement_record("q002")],
        Price(0.10, 0.50),
        commit="a" * 40,
        created_at=NOW,
    )

    assert [row["id"] for row in result["questions"]] == ["q002"]
    assert (result["status"], result["run"]["split"]) == ("tam", "test")
