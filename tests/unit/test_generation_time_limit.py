"""``may_call_model``: the caller decides whether there is still time to ask the model."""

import json
from collections.abc import Callable, Sequence

import pytest
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from fake_retriever import FakeRetriever

from exegesis.generation.models import Outcome, RefusalReason
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService, AnswerTimeoutError
from exegesis.retrieval.ports import RetrievedChunk

QUESTION = "İhbar süresi nedir?"
GOOD = json.dumps(
    {"answer": "Cevap.", "citations": [{"kanun_no": 4857, "madde_no": "17"}], "no_source": False}
)
BAD = "not json"


def service(llm: FakeLLMProvider, score: float = 0.9) -> AnswerService:
    chunk = RetrievedChunk(kanun_no=4857, sira=0, articles=((4857, "17"),), score=score)
    return AnswerService(
        retriever=FakeRetriever([chunk]),
        passages=FakePassageSource({(4857, 0): "Madde 17 metni"}),
        llm=llm,
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )


def answers(values: Sequence[bool]) -> Callable[[], bool]:
    """Returns the given values in order."""
    remaining = iter(values)
    return lambda: next(remaining)


def test_no_model_call_starts_without_time_for_a_whole_call() -> None:
    llm = FakeLLMProvider([GOOD])

    with pytest.raises(AnswerTimeoutError):
        service(llm).answer(QUESTION, answers([False]))

    # The reply is still there: the model was not asked.
    assert service(llm).answer(QUESTION).outcome is Outcome.ANSWERED


def test_an_unusable_reply_is_not_asked_for_again_without_time() -> None:
    llm = FakeLLMProvider([BAD, GOOD])

    with pytest.raises(AnswerTimeoutError):
        service(llm).answer(QUESTION, answers([True, False]))

    assert service(llm).answer(QUESTION).outcome is Outcome.ANSWERED


def test_answers_when_there_is_time_for_every_call() -> None:
    answer = service(FakeLLMProvider([BAD, GOOD])).answer(QUESTION, answers([True, True]))

    assert answer.outcome is Outcome.ANSWERED


def test_a_refusal_before_the_model_needs_no_time() -> None:
    answer = service(FakeLLMProvider([]), score=0.1).answer(QUESTION, answers([]))

    assert answer.refusal_reason is RefusalReason.LOW_RETRIEVAL
