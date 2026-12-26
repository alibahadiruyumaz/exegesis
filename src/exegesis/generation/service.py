"""Answers a question from retrieved passages, or says why it cannot (FR-5, FR-6, FR-7)."""

from collections.abc import Callable, Sequence

from exegesis.generation.citations import CitationValidator
from exegesis.generation.disclaimer import DISCLAIMER
from exegesis.generation.models import (
    Answer,
    Citation,
    CitedArticle,
    Outcome,
    Passage,
    RefusalReason,
)
from exegesis.generation.parse import ReplyParseError, parse_model_reply
from exegesis.generation.ports import LLMProvider, PassageSource
from exegesis.generation.prompt import build_request
from exegesis.generation.refusal import RefusalPolicy
from exegesis.retrieval.ports import Retriever

SNIPPET_LIMIT = 300


class AnswerTimeoutError(RuntimeError):
    """There was no time left to ask the model, or to wait for the answer."""


class AnswerService:
    """Retrieves, asks the model and accepts only an answer with verified citations.

    A reply that breaks the contract, has a blank answer or cites an article that
    was not retrieved is asked for once more with the same request; if the second
    reply fails too, the outcome is ``UNVERIFIED``. ``LLMError`` and
    ``LookupError`` are not caught.

    Known limits: the snippet is the start of the passage, so with fixed-size
    chunks it may not show the cited article. No test checks that the second
    request equals the first (the fakes keep no call record); the request is
    built once, before the loop.
    """

    def __init__(
        self,
        retriever: Retriever,
        passages: PassageSource,
        llm: LLMProvider,
        policy: RefusalPolicy,
        k: int,
    ) -> None:
        self._retriever = retriever
        self._passages = passages
        self._llm = llm
        self._policy = policy
        self._k = k
        self._validator = CitationValidator()

    def answer(self, question: str, may_call_model: Callable[[], bool] | None = None) -> Answer:
        """Answer the question.

        ``may_call_model`` is asked before every model call; if it says no, the call is not
        made and ``AnswerTimeoutError`` is raised. Without it there is no time limit.
        """
        chunks = self._retriever.retrieve(question, self._k)
        if self._policy.should_refuse(chunks):
            return _answer(Outcome.REFUSED, refusal_reason=RefusalReason.LOW_RETRIEVAL)
        passages = self._passages.passages(chunks)
        request = build_request(question, passages)
        for _ in range(2):
            if may_call_model is not None and not may_call_model():
                raise AnswerTimeoutError("no time left for a model call")
            raw = self._llm.complete(request)
            try:
                reply = parse_model_reply(raw)
            except ReplyParseError:
                continue
            if reply.no_source:
                return _answer(Outcome.REFUSED, refusal_reason=RefusalReason.NO_SOURCE)
            if reply.answer.strip() == "":
                continue
            result = self._validator.validate(reply.citations, passages)
            if result.ok:
                citations = tuple(_citation(article, passages) for article in result.matched)
                return _answer(Outcome.ANSWERED, text=reply.answer, citations=citations)
        return _answer(Outcome.UNVERIFIED)


def _citation(article: CitedArticle, passages: Sequence[Passage]) -> Citation:
    """Cut the snippet from the first retrieved passage that carries the article."""
    key = (article.kanun_no, article.madde_no)
    text = next(passage.text for passage in passages if key in passage.articles)
    return Citation(article.kanun_no, article.madde_no, text[:SNIPPET_LIMIT])


def _answer(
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
        disclaimer=DISCLAIMER,
    )
