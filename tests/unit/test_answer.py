"""``Answer`` cannot be built in a state its docstring rules out."""

import pytest

from exegesis.generation.models import Answer, Citation, Outcome, RefusalReason

CITATION = Citation(kanun_no=4857, madde_no="41", snippet="Fazla çalışma")


def answer(
    outcome: Outcome,
    *,
    text: str = "",
    citations: tuple[Citation, ...] = (),
    refusal_reason: RefusalReason | None = None,
) -> Answer:
    return Answer(
        outcome=outcome,
        text=text,
        citations=citations,
        refusal_reason=refusal_reason,
        disclaimer="Hukuki tavsiye değildir.",
    )


@pytest.mark.parametrize("outcome", [Outcome.REFUSED, Outcome.UNVERIFIED])
def test_rejects_text_unless_answered(outcome: Outcome) -> None:
    with pytest.raises(ValueError, match="text"):
        answer(outcome, text="Haftalık çalışma süresi 45 saattir.")


@pytest.mark.parametrize("outcome", [Outcome.REFUSED, Outcome.UNVERIFIED])
def test_rejects_citations_unless_answered(outcome: Outcome) -> None:
    with pytest.raises(ValueError, match="citations"):
        answer(outcome, citations=(CITATION,))


@pytest.mark.parametrize("outcome", [Outcome.ANSWERED, Outcome.UNVERIFIED])
def test_rejects_a_refusal_reason_unless_refused(outcome: Outcome) -> None:
    with pytest.raises(ValueError, match="refusal_reason"):
        answer(outcome, refusal_reason=RefusalReason.NO_SOURCE)


def test_accepts_the_three_valid_outcomes() -> None:
    answered = answer(Outcome.ANSWERED, text="Cevap", citations=(CITATION,))
    refused = answer(Outcome.REFUSED, refusal_reason=RefusalReason.NO_SOURCE)
    unverified = answer(Outcome.UNVERIFIED)

    assert (answered.text, answered.citations) == ("Cevap", (CITATION,))
    assert refused.refusal_reason is RefusalReason.NO_SOURCE
    assert unverified.outcome is Outcome.UNVERIFIED
