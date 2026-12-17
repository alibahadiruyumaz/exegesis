"""Request and response bodies of the HTTP API (FR-4)."""

from typing import Annotated, Literal

from pydantic import BaseModel, StringConstraints, field_validator

from exegesis.generation.models import Answer, Outcome, RefusalReason
from exegesis.generation.prompt import sanitize

Reason = Literal["low_retrieval", "no_source", "unverified"]

_REFUSAL_REASONS: dict[RefusalReason, Reason] = {
    RefusalReason.LOW_RETRIEVAL: "low_retrieval",
    RefusalReason.NO_SOURCE: "no_source",
}


class AskRequest(BaseModel):
    # The length is checked after the surrounding whitespace is removed.
    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
    ]

    @field_validator("question")
    @classmethod
    def _has_a_visible_character(cls, value: str) -> str:
        # Checks only; the question is kept as sent. A question of control or format
        # characters would reach the model as nothing.
        if sanitize(value).strip() == "":
            raise ValueError("the question has no visible character")
        return value


class CitationBody(BaseModel):
    kanun_no: int
    madde_no: str
    snippet: str


class AskResponse(BaseModel):
    answer: str
    citations: list[CitationBody]
    refused: bool
    reason: Reason | None
    disclaimer: str
    request_id: str

    @classmethod
    def from_answer(cls, answer: Answer, request_id: str) -> "AskResponse":
        reason: Reason | None = None
        if answer.outcome is Outcome.UNVERIFIED:
            reason = "unverified"
        elif answer.refusal_reason is not None:
            reason = _REFUSAL_REASONS[answer.refusal_reason]
        return cls(
            answer=answer.text,
            citations=[
                CitationBody(kanun_no=c.kanun_no, madde_no=c.madde_no, snippet=c.snippet)
                for c in answer.citations
            ],
            refused=answer.outcome is not Outcome.ANSWERED,
            reason=reason,
            disclaimer=answer.disclaimer,
            request_id=request_id,
        )
