"""The answer and judgement loops with fake providers: no network, model or database."""

import json
from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from run_records import IDENTITY, answer_record, judgement_record, manifest, passage_ref

from exegesis.evaluation import answer_eval
from exegesis.evaluation.answer_eval import (
    Price,
    RunOutcome,
    UsageMeter,
    run_answers,
    run_judgements,
    text_sha256,
)
from exegesis.evaluation.gold_set import ExpectedArticle, GoldItem, Split, Status, Verification
from exegesis.evaluation.judge import JudgeQuotaError
from exegesis.evaluation.run_store import (
    PassageRef,
    RunError,
    append_answer,
    append_judgement,
    create_run,
    load_answers,
    load_judgements,
)
from exegesis.generation.ports import LLMError, LLMProvider, LLMRequest, Usage
from exegesis.retrieval.ports import RetrievedChunk

TEXT = "Madde 1 metni."
PRICE = Price(0.10, 0.50)
ANSWER = json.dumps(
    {"answer": "Cevap.", "citations": [{"kanun_no": 4857, "madde_no": "1"}], "no_source": False}
)
BAD_CITATION = ANSWER.replace('"madde_no": "1"', '"madde_no": "9"')
NO_SOURCE = json.dumps({"answer": "", "citations": [], "no_source": True})
VERDICT = json.dumps({"claims": [{"claim": "iddia", "supported": True}]})


def item(item_id: str, split: Split = Split.DEV, status: Status = Status.VERIFIED) -> GoldItem:
    return GoldItem(
        id=item_id,
        question=f"soru {item_id}",
        split=split,
        answerable=True,
        expected=(ExpectedArticle(4857, "1", None),),
        reference_answer="referans",
        verification=Verification(status, "Ali", date(2026, 12, 8), None),
        batch="t",
    )


class OneChunk:
    def __init__(self, score: float = 0.9) -> None:
        self._score = score

    def retrieve(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        return [RetrievedChunk(4857, 0, ((4857, "1"),), self._score)]


class Failing:
    def __init__(self, error: LLMError) -> None:
        self._error = error

    def complete(self, request: LLMRequest) -> str:
        raise self._error


class Metered:
    """Reports a fixed usage for every reply, as an adapter does."""

    def __init__(self, inner: LLMProvider, meter: UsageMeter, usage: Usage) -> None:
        self._inner, self._meter, self._usage = inner, meter, usage

    def complete(self, request: LLMRequest) -> str:
        reply = self._inner.complete(request)
        self._meter.add(self._usage)
        return reply


PASSAGES = FakePassageSource({(4857, 0): TEXT})


@pytest.fixture
def run(tmp_path: Path) -> Path:
    folder = tmp_path / "r1"
    create_run(folder, manifest())
    return folder


def answers(
    run: Path,
    items: list[GoldItem],
    llm: LLMProvider,
    meter: UsageMeter | None = None,
    score: float = 0.9,
) -> RunOutcome:
    return run_answers(
        run, items, OneChunk(score), PASSAGES, llm, meter or UsageMeter(), PRICE, lambda: 0.0
    )


def judgements(run: Path, items: list[GoldItem], judge: LLMProvider) -> RunOutcome:
    return run_judgements(run, items, PASSAGES, judge, IDENTITY, UsageMeter(), lambda: 0.0)


def test_a_dev_run_asks_only_the_verified_dev_questions(run: Path) -> None:
    items = [item("q001"), item("q002", Split.TEST), item("q003", status=Status.DRAFT)]

    outcome = answers(run, items, FakeLLMProvider([ANSWER] * 3))

    assert outcome == RunOutcome((), None)
    assert [record.id for record in load_answers(run)] == ["q001"]


def test_records_what_the_answer_rests_on_without_the_passage_text(run: Path) -> None:
    meter = UsageMeter()
    llm = Metered(FakeLLMProvider([ANSWER]), meter, Usage(700, 90))

    answers(run, [item("q001")], llm, meter)

    (record,) = load_answers(run)
    assert (record.status, record.answer, record.calls) == ("answered", "Cevap.", 1)
    assert (record.input_tokens, record.output_tokens) == (700, 90)
    assert record.passages == (PassageRef(4857, 0, ("1",), 0.9, text_sha256(TEXT)),)
    assert TEXT not in (run / "answers.jsonl").read_text(encoding="utf-8")


def test_keeps_both_replies_of_a_regenerated_answer(run: Path) -> None:
    answers(run, [item("q001")], FakeLLMProvider([BAD_CITATION, ANSWER]))

    (record,) = load_answers(run)
    assert (record.status, record.calls) == ("answered", 2)
    assert record.raw_replies == (BAD_CITATION, ANSWER)


def test_uses_the_threshold_of_the_manifest(run: Path) -> None:
    # The manifest says 0.25; no reply is needed below it.
    answers(run, [item("q001")], FakeLLMProvider([]), score=0.2)

    (record,) = load_answers(run)
    assert (record.status, record.refusal_reason, record.calls) == ("refused", "low_retrieval", 0)


def test_asks_again_only_after_a_provider_fault(run: Path) -> None:
    items = [item(f"q00{number}") for number in range(1, 5)]
    append_answer(run, answer_record("q001", status="error", error_kind="llm_error"))
    append_answer(run, answer_record("q002", status="unverified"))
    append_answer(run, answer_record("q003", status="refused", refusal_reason="no_source"))
    append_answer(run, answer_record("q004", status="provider_refusal", error_kind="refusal"))

    outcome = answers(run, items, FakeLLMProvider([ANSWER] * 4))

    assert outcome == RunOutcome((), None)
    new = load_answers(run)[4:]
    assert [(record.id, record.attempt, record.status) for record in new] == [
        ("q001", 2, "answered")
    ]


def test_gives_up_on_a_question_after_three_attempts(run: Path) -> None:
    llm = Failing(LLMError("down"))

    for _ in range(4):
        outcome = answers(run, [item("q001")], llm)

    assert outcome == RunOutcome(("q001",), None)
    assert [record.attempt for record in load_answers(run)] == [1, 2, 3]


def test_a_provider_refusal_is_a_result_not_an_error(run: Path) -> None:
    outcome = answers(run, [item("q001")], Failing(LLMError("declined", "refusal")))

    assert outcome == RunOutcome((), None)
    assert load_answers(run)[0].status == "provider_refusal"


def test_stops_before_the_next_question_when_the_cost_limit_is_reached(run: Path) -> None:
    meter = UsageMeter()
    # 1M input and 1M output tokens cost 0.60 USD, over the 0.50 limit.
    llm = Metered(FakeLLMProvider([ANSWER] * 2), meter, Usage(1_000_000, 1_000_000))

    outcome = answers(run, [item("q001"), item("q002")], llm, meter)

    assert outcome == RunOutcome(("q002",), "cost_limit")
    # A resume reads the cost already spent and asks nothing.
    assert answers(run, [item("q001"), item("q002")], llm, meter).stopped == "cost_limit"
    assert len(load_answers(run)) == 1


def answered(run: Path, *ids: str) -> list[GoldItem]:
    for item_id in ids:
        append_answer(
            run,
            answer_record(item_id, passages=(passage_ref(text_sha256=text_sha256(TEXT)),)),
        )
    return [item(item_id) for item_id in ids]


def test_judges_each_answered_question_once(run: Path) -> None:
    items = answered(run, "q001")
    append_answer(run, answer_record("q002", status="refused", refusal_reason="no_source"))
    items.append(item("q002"))

    assert judgements(run, items, FakeLLMProvider([VERDICT])) == RunOutcome((), None)
    assert judgements(run, items, FakeLLMProvider([])) == RunOutcome((), None)
    assert [(j.id, j.identity) for j in load_judgements(run)] == [("q001", IDENTITY)]


def test_keeps_a_broken_reply_and_asks_again_up_to_three_times(run: Path) -> None:
    items = answered(run, "q001")

    for _ in range(4):
        outcome = judgements(run, items, FakeLLMProvider(["not json"]))

    assert outcome == RunOutcome(("q001",), None)
    assert [(j.attempt, j.error_kind) for j in load_judgements(run)] == [
        (1, "parse_error"),
        (2, "parse_error"),
        (3, "parse_error"),
    ]


def test_stops_at_the_call_limit_counting_failed_calls(
    run: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(answer_eval, "MAX_JUDGE_CALLS", 2)
    items = answered(run, "q001", "q002")
    judgements(run, items[:1], FakeLLMProvider(["not json"]))

    outcome = judgements(run, items, FakeLLMProvider([VERDICT, VERDICT]))

    assert outcome == RunOutcome(("q002",), "call_limit")
    assert len(load_judgements(run)) == 2


def test_the_call_limit_is_thirty() -> None:
    assert answer_eval.MAX_JUDGE_CALLS == 30


def test_keeps_what_was_judged_when_the_quota_runs_out(run: Path) -> None:
    items = answered(run, "q001", "q002")

    class OneThenQuota:
        replies = [VERDICT]

        def complete(self, request: LLMRequest) -> str:
            if not self.replies:
                raise JudgeQuotaError("quota")
            return self.replies.pop()

    outcome = judgements(run, items, OneThenQuota())

    assert outcome == RunOutcome(("q002",), "quota")
    assert [j.id for j in load_judgements(run)] == ["q001"]


def test_refuses_to_add_to_judgements_of_another_judge(run: Path) -> None:
    items = answered(run, "q001", "q002")
    other = replace(IDENTITY, prompt_sha256="0" * 64)
    append_judgement(run, judgement_record("q001", identity=other))

    with pytest.raises(RunError, match="another judge"):
        judgements(run, items, FakeLLMProvider([VERDICT]))

    assert len(load_judgements(run)) == 1


@pytest.mark.parametrize(
    "source",
    [FakePassageSource({(4857, 0): "Değişmiş metin."}), FakePassageSource({})],
    ids=["changed", "gone"],
)
def test_stops_before_any_call_when_a_passage_is_not_the_one_answered(
    run: Path, source: FakePassageSource
) -> None:
    items = answered(run, "q001")

    with pytest.raises(RunError, match="q001"):
        run_judgements(
            run, items, source, FakeLLMProvider([VERDICT]), IDENTITY, UsageMeter(), lambda: 0.0
        )

    assert load_judgements(run) == []


def test_a_test_run_asks_only_the_test_questions(tmp_path: Path) -> None:
    folder = tmp_path / "test-run"
    create_run(folder, manifest(split="test"))
    items = [item("q001"), item("q002", Split.TEST), item("q003", Split.TEST, Status.DRAFT)]

    outcome = answers(folder, items, FakeLLMProvider([ANSWER] * 3))

    assert outcome == RunOutcome((), None)
    assert [record.id for record in load_answers(folder)] == ["q002"]


def test_a_test_run_is_judged_over_the_test_questions(tmp_path: Path) -> None:
    folder = tmp_path / "test-run"
    create_run(folder, manifest(split="test"))
    answered(folder, "q001", "q002")

    outcome = judgements(
        folder, [item("q001"), item("q002", Split.TEST)], FakeLLMProvider([VERDICT])
    )

    assert outcome == RunOutcome((), None)
    assert [j.id for j in load_judgements(folder)] == ["q002"]


@pytest.mark.parametrize("step", [answers, judgements])
def test_an_unknown_split_in_the_manifest_is_refused(
    tmp_path: Path, step: Callable[[Path, list[GoldItem], LLMProvider], RunOutcome]
) -> None:
    folder = tmp_path / "other-run"
    create_run(folder, manifest(split="train"))

    with pytest.raises(RunError, match="split"):
        step(folder, [item("q001")], FakeLLMProvider([ANSWER]))


class Script:
    """Gives the next reply, or raises the next error."""

    def __init__(self, *steps: str | LLMError) -> None:
        self._steps = list(steps)

    def complete(self, request: LLMRequest) -> str:
        step = self._steps.pop(0)
        if isinstance(step, LLMError):
            raise step
        return step


DOWN = LLMError("down")
DECLINED = LLMError("declined", "refusal")
FIVE = [f"q00{number}" for number in range(1, 6)]


def test_stops_after_three_provider_faults_in_a_row_and_resumes(run: Path) -> None:
    items = [item(item_id) for item_id in FIVE]

    outcome = answers(run, items, Script(DOWN, DOWN, DOWN))

    assert outcome == RunOutcome(tuple(FIVE), "provider_fault")
    assert [record.id for record in load_answers(run)] == FIVE[:3]
    assert answers(run, items, FakeLLMProvider([ANSWER] * 5)) == RunOutcome((), None)


def test_a_reply_resets_the_fault_count_and_a_provider_refusal_does_not_add_to_it(
    run: Path,
) -> None:
    items = [item(item_id) for item_id in FIVE]

    outcome = answers(run, items, Script(DOWN, DOWN, ANSWER, DOWN, DECLINED))

    assert outcome == RunOutcome(("q001", "q002", "q004"), None)


def test_a_provider_refusal_does_not_reset_the_fault_count(run: Path) -> None:
    items = [item(item_id) for item_id in FIVE]

    outcome = answers(run, items, Script(DOWN, DOWN, DECLINED, DOWN))

    assert outcome.stopped == "provider_fault"
    assert len(load_answers(run)) == 4


def test_judging_stops_after_three_provider_faults_in_a_row_and_continues_later(
    run: Path,
) -> None:
    items = answered(run, *FIVE)

    outcome = judgements(run, items, Script(DOWN, DOWN, DOWN))

    assert outcome == RunOutcome(tuple(FIVE), "provider_fault")
    assert [j.id for j in load_judgements(run)] == FIVE[:3]
    assert judgements(run, items, FakeLLMProvider([VERDICT] * 5)) == RunOutcome((), None)


def test_judging_counts_neither_broken_replies_nor_refusals_and_a_verdict_resets(
    run: Path,
) -> None:
    items = answered(run, *FIVE)

    outcome = judgements(run, items, Script(DOWN, DOWN, VERDICT, DOWN, "not json"))

    assert outcome.stopped is None
    assert len(load_judgements(run)) == 5


def test_a_broken_reply_does_not_reset_the_judge_fault_count(run: Path) -> None:
    items = answered(run, *FIVE)

    outcome = judgements(run, items, Script(DOWN, DOWN, "not json", DECLINED, DOWN))

    assert outcome.stopped == "provider_fault"
    assert len(load_judgements(run)) == 5
