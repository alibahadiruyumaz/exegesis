import json
from collections.abc import Sequence

import pytest
from fake_llm_provider import FakeLLMProvider
from fake_passage_source import FakePassageSource
from fake_retriever import FakeRetriever

from exegesis.generation.disclaimer import DISCLAIMER
from exegesis.generation.models import Citation, Outcome, RefusalReason
from exegesis.generation.ports import LLMError
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import SNIPPET_LIMIT, AnswerService
from exegesis.retrieval.ports import RetrievedChunk

QUESTION = "İhbar süresi nedir?"
A = (4857, "17")
B = (6698, "5")
NOT_RETRIEVED = (4857, "99")
TEXTS = {(4857, 0): "Madde 17 metni", (6698, 0): "Madde 5 metni"}


def chunk(article: tuple[int, str], score: float = 0.9) -> RetrievedChunk:
    return RetrievedChunk(kanun_no=article[0], sira=0, articles=(article,), score=score)


def reply(
    answer: str = "Cevap.",
    cited: Sequence[tuple[int, str]] = (A,),
    no_source: bool = False,
) -> str:
    citations = [{"kanun_no": kanun_no, "madde_no": madde_no} for kanun_no, madde_no in cited]
    return json.dumps({"answer": answer, "citations": citations, "no_source": no_source})


GOOD = reply()
BAD = reply(cited=(NOT_RETRIEVED,))
NO_SOURCE = reply(cited=(), no_source=True)


def service(
    replies: Sequence[str],
    chunks: Sequence[RetrievedChunk] = (chunk(A),),
    texts: dict[tuple[int, int], str] = TEXTS,
) -> AnswerService:
    return AnswerService(
        retriever=FakeRetriever(chunks),
        passages=FakePassageSource(texts),
        llm=FakeLLMProvider(replies),
        policy=RefusalPolicy(min_top_score=0.5),
        k=5,
    )


def test_refuses_without_calling_the_model_when_retrieval_is_below_threshold() -> None:
    # The provider has no reply: asking it would raise LLMError.
    answer = service([], chunks=[chunk(A, score=0.1)]).answer(QUESTION)

    assert answer.outcome is Outcome.REFUSED
    assert answer.refusal_reason is RefusalReason.LOW_RETRIEVAL
    assert answer.text == ""
    assert answer.citations == ()


def test_refuses_when_model_reports_no_source() -> None:
    answer = service([NO_SOURCE]).answer(QUESTION)

    assert answer.outcome is Outcome.REFUSED
    assert answer.refusal_reason is RefusalReason.NO_SOURCE


def test_drops_citations_when_model_reports_no_source() -> None:
    answer = service([reply(cited=(A,), no_source=True)]).answer(QUESTION)

    assert answer.outcome is Outcome.REFUSED
    assert answer.text == ""
    assert answer.citations == ()


@pytest.mark.parametrize(
    ("replies", "outcome"),
    [
        ([GOOD], Outcome.ANSWERED),
        ([NO_SOURCE], Outcome.REFUSED),
        ([BAD, BAD], Outcome.UNVERIFIED),
    ],
)
def test_every_outcome_carries_the_disclaimer(replies: list[str], outcome: Outcome) -> None:
    answer = service(replies).answer(QUESTION)

    assert answer.outcome is outcome
    assert answer.disclaimer == DISCLAIMER
    assert "hukuki tavsiye değildir" in answer.disclaimer


def test_regenerates_once_after_an_invalid_citation() -> None:
    answer = service([BAD, GOOD]).answer(QUESTION)

    assert answer.outcome is Outcome.ANSWERED
    assert answer.text == "Cevap."
    assert answer.citations == (Citation(4857, "17", "Madde 17 metni"),)
    assert answer.refusal_reason is None


def test_returns_unverified_after_two_invalid_replies() -> None:
    # The third reply is valid; it must never be asked for.
    answer = service([BAD, BAD, GOOD]).answer(QUESTION)

    assert answer.outcome is Outcome.UNVERIFIED
    assert answer.citations == ()
    assert answer.refusal_reason is None


def test_unverified_answer_carries_no_model_text() -> None:
    unverified = reply(answer="Uydurma cevap.", cited=(NOT_RETRIEVED,))

    answer = service([unverified, unverified]).answer(QUESTION)

    assert answer.outcome is Outcome.UNVERIFIED
    assert answer.text == ""


def test_snippet_comes_from_the_retrieved_passage() -> None:
    answer = service([reply(answer="Modelin kendi metni.")]).answer(QUESTION)

    assert [citation.snippet for citation in answer.citations] == ["Madde 17 metni"]


def test_snippet_comes_from_the_passage_that_carries_the_cited_article() -> None:
    answer = service([reply(cited=(B,))], chunks=[chunk(A), chunk(B)]).answer(QUESTION)

    assert answer.citations == (Citation(6698, "5", "Madde 5 metni"),)


def test_snippet_is_cut_at_the_limit() -> None:
    text = "a" * SNIPPET_LIMIT + "b" * 50

    answer = service([GOOD], texts={(4857, 0): text}).answer(QUESTION)

    assert [citation.snippet for citation in answer.citations] == ["a" * SNIPPET_LIMIT]


def test_model_failure_is_not_turned_into_an_answer() -> None:
    with pytest.raises(LLMError):
        service([]).answer(QUESTION)


def test_unknown_chunk_is_not_turned_into_a_refusal() -> None:
    with pytest.raises(LookupError):
        service([GOOD], texts={}).answer(QUESTION)


def test_retries_a_reply_that_does_not_follow_the_contract() -> None:
    answer = service(["bozuk", GOOD]).answer(QUESTION)

    assert answer.outcome is Outcome.ANSWERED


def test_blank_answer_is_not_accepted() -> None:
    blank = reply(answer=" \n ")

    retried = service([blank, GOOD]).answer(QUESTION)
    twice_blank = service([blank, blank]).answer(QUESTION)

    assert retried.outcome is Outcome.ANSWERED
    assert retried.text == "Cevap."
    assert twice_blank.outcome is Outcome.UNVERIFIED
