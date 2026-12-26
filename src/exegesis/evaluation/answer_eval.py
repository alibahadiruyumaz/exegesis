"""Runs the questions of a run's split through ``AnswerService`` and judges the answers (FR-8).

Both loops write one record per question as they go and skip what is already
done, so running them again only does what failed. An answer is asked for again
only after a provider fault: a refusal, ``unverified`` and a provider refusal are
results. The manifest's split selects the questions; the command line guards the
test split.
"""

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path

from exegesis.evaluation.gold_set import GoldItem, Split, Status
from exegesis.evaluation.judge import Claim, JudgeParseError, JudgeQuotaError, judge_answer
from exegesis.evaluation.run_store import (
    AnswerRecord,
    ArticleRef,
    JudgeIdentity,
    JudgementRecord,
    PassageRef,
    RunError,
    append_answer,
    append_judgement,
    load_answers,
    load_judgements,
    load_run_manifest,
)
from exegesis.generation.models import Answer, Passage
from exegesis.generation.ports import LLMError, LLMProvider, LLMRequest, PassageSource, Usage
from exegesis.generation.refusal import RefusalPolicy
from exegesis.generation.service import AnswerService
from exegesis.retrieval.ports import RetrievedChunk, Retriever

ANSWERED = "answered"
REFUSED = "refused"
UNVERIFIED = "unverified"
PROVIDER_REFUSAL = "provider_refusal"
ERROR = "error"

MAX_ANSWER_ATTEMPTS = 3  # the first run and two resumes
MAX_JUDGE_ATTEMPTS = 3
MAX_JUDGE_CALLS = 30  # per run folder, failed calls included
MAX_RUN_COST_USD = 0.50  # estimated cost of the answers in one run folder
MAX_FAULTS_IN_A_ROW = 3  # provider faults before a loop gives up for now


@dataclass(frozen=True, slots=True)
class Price:
    usd_per_million_input: float
    usd_per_million_output: float

    def cost(self, input_tokens: int, output_tokens: int) -> float:
        return (
            input_tokens * self.usd_per_million_input + output_tokens * self.usd_per_million_output
        ) / 1_000_000


class UsageMeter:
    """Adds up the tokens an adapter reports between two ``take`` calls."""

    def __init__(self) -> None:
        self._input = 0
        self._output = 0

    def add(self, usage: Usage) -> None:
        self._input += usage.input_tokens
        self._output += usage.output_tokens

    def take(self) -> Usage:
        usage = Usage(self._input, self._output)
        self._input = self._output = 0
        return usage


@dataclass
class _FaultStreak:
    """Counts provider faults in a row within one loop; a resume starts again at zero.

    A reply resets it. A provider refusal or an unreadable reply is neither a
    fault nor a reset.
    """

    count: int = 0

    def add(self, fault: bool, reply: bool) -> bool:
        """Note one question; say whether the loop should stop."""
        if fault:
            self.count += 1
        elif reply:
            self.count = 0
        return self.count >= MAX_FAULTS_IN_A_ROW


@dataclass(frozen=True, slots=True)
class RunOutcome:
    """``failed`` lists the questions still without a result; ``stopped`` says why
    the loop ended before the last question, if it did."""

    failed: tuple[str, ...]
    stopped: str | None

    @property
    def complete(self) -> bool:
        return not self.failed and self.stopped is None


def split_questions(items: Sequence[GoldItem], split: str) -> list[GoldItem]:
    """The verified questions of a manifest's split; ``RunError`` for an unknown one."""
    if split not in list(Split):
        raise RunError(f"unknown split in the manifest: {split!r}")
    return [
        item
        for item in items
        if item.split == split and item.verification.status is Status.VERIFIED
    ]


def text_sha256(text: str) -> str:
    return sha256(text.encode("utf-8")).hexdigest()


@dataclass
class _RecordingRetriever:
    """Keeps the chunks of the last search, which ``Answer`` does not carry."""

    inner: Retriever
    last: Sequence[RetrievedChunk] = ()

    def retrieve(self, question: str, k: int) -> Sequence[RetrievedChunk]:
        self.last = self.inner.retrieve(question, k)
        return self.last


@dataclass
class _RecordingLLM:
    """Keeps the raw replies and counts the calls of one question."""

    inner: LLMProvider
    calls: int = 0
    replies: list[str] = field(default_factory=list)

    def complete(self, request: LLMRequest) -> str:
        self.calls += 1
        reply = self.inner.complete(request)
        self.replies.append(reply)
        return reply


def run_answers(
    folder: Path,
    items: Sequence[GoldItem],
    retriever: Retriever,
    passages: PassageSource,
    llm: LLMProvider,
    meter: UsageMeter,
    price: Price,
    clock: Callable[[], float],
) -> RunOutcome:
    """Ask every question of the split that has no result yet.

    The manifest sets the split, k and the threshold.

    ``meter`` must be the one ``llm`` reports its usage to. Only ``LLMError`` is
    recorded per question; a retrieval or database fault ends the run.
    """
    manifest = load_run_manifest(folder)
    questions = split_questions(items, manifest.split)
    records = load_answers(folder)
    spent = sum(price.cost(r.input_tokens, r.output_tokens) for r in records)
    latest = {record.id: record for record in records}
    stopped = None
    streak = _FaultStreak()
    for item in questions:
        previous = latest.get(item.id)
        if previous and (previous.status != ERROR or previous.attempt >= MAX_ANSWER_ATTEMPTS):
            continue
        if spent >= MAX_RUN_COST_USD:
            stopped = "cost_limit"
            break
        record = _ask(
            item,
            1 if previous is None else previous.attempt + 1,
            (retriever, passages, llm, meter),
            (manifest.k, RefusalPolicy(manifest.min_top_score)),
            clock,
        )
        append_answer(folder, record)
        latest[item.id] = record
        spent += price.cost(record.input_tokens, record.output_tokens)
        replied = record.calls > 0 and record.status != PROVIDER_REFUSAL
        if streak.add(record.status == ERROR, replied):
            stopped = "provider_fault"
            break
    failed = tuple(
        item.id for item in questions if item.id not in latest or latest[item.id].status == ERROR
    )
    return RunOutcome(failed, stopped)


def _ask(
    item: GoldItem,
    attempt: int,
    parts: tuple[Retriever, PassageSource, LLMProvider, UsageMeter],
    settings: tuple[int, RefusalPolicy],
    clock: Callable[[], float],
) -> AnswerRecord:
    retriever, passages, llm, meter = parts
    k, policy = settings
    recording_retriever = _RecordingRetriever(retriever)
    recording_llm = _RecordingLLM(llm)
    service = AnswerService(recording_retriever, passages, recording_llm, policy, k)
    answer: Answer | None = None
    error_kind: str | None = None
    meter.take()
    started = clock()
    try:
        answer = service.answer(item.question)
    except LLMError as error:
        error_kind = error.kind or "llm_error"
    seconds = clock() - started
    usage = meter.take()
    chunks = recording_retriever.last
    texts = passages.passages(chunks) if chunks else []
    status, reason = _status(answer, error_kind)
    return AnswerRecord(
        id=item.id,
        attempt=attempt,
        status=status,
        refusal_reason=reason,
        answer="" if answer is None else answer.text,
        citations=()
        if answer is None
        else tuple(ArticleRef(c.kanun_no, c.madde_no) for c in answer.citations),
        raw_replies=tuple(recording_llm.replies),
        passages=tuple(
            PassageRef(
                chunk.kanun_no,
                chunk.sira,
                tuple(madde_no for _, madde_no in chunk.articles),
                chunk.score,
                text_sha256(passage.text),
            )
            for chunk, passage in zip(chunks, texts, strict=True)
        ),
        input_tokens=usage.input_tokens,
        output_tokens=usage.output_tokens,
        calls=recording_llm.calls,
        seconds=seconds,
        error_kind=error_kind,
    )


def _status(answer: Answer | None, error_kind: str | None) -> tuple[str, str | None]:
    if answer is None:
        return (PROVIDER_REFUSAL if error_kind == "refusal" else ERROR), None
    reason = None if answer.refusal_reason is None else answer.refusal_reason.value
    return answer.outcome.value, reason


def run_judgements(
    folder: Path,
    items: Sequence[GoldItem],
    passages: PassageSource,
    judge: LLMProvider,
    identity: JudgeIdentity,
    meter: UsageMeter,
    clock: Callable[[], float],
) -> RunOutcome:
    """Judge every answered question of a run that has no verdict yet.

    Raises ``RunError``, before the first call, for an unknown split,
    judgements of another judge identity, or a passage whose text has changed.
    """
    questions = split_questions(items, load_run_manifest(folder).split)
    judgements = load_judgements(folder)
    if any(judgement.identity != identity for judgement in judgements):
        raise RunError(
            "judgements.jsonl was written by another judge model, setting or prompt; "
            "copy manifest.json and answers.jsonl to a new folder to judge again"
        )
    latest = {record.id: record for record in load_answers(folder)}
    pending = [
        (item, latest[item.id], _stored_passages(latest[item.id], passages))
        for item in questions
        if item.id in latest and latest[item.id].status == ANSWERED
    ]
    done = {j.id for j in judgements if j.error_kind is None}
    calls = len(judgements)
    stopped = None
    streak = _FaultStreak()
    for item, record, texts in pending:
        attempt = 1 + sum(j.id == item.id for j in judgements)
        if item.id in done or attempt > MAX_JUDGE_ATTEMPTS:
            continue
        if calls >= MAX_JUDGE_CALLS:
            stopped = "call_limit"
            break
        meter.take()
        started = clock()
        try:
            claims, error_kind, fault = _judge(judge, item.question, texts, record.answer)
        except JudgeQuotaError:
            stopped = "quota"  # not recorded: no verdict was asked of the model
            break
        usage = meter.take()
        append_judgement(
            folder,
            JudgementRecord(
                item.id,
                attempt,
                claims,
                identity,
                usage.input_tokens,
                usage.output_tokens,
                clock() - started,
                error_kind,
            ),
        )
        calls += 1
        if error_kind is None:
            done.add(item.id)
        if streak.add(fault, error_kind is None):
            stopped = "provider_fault"
            break
    return RunOutcome(tuple(i.id for i, _, _ in pending if i.id not in done), stopped)


def _judge(
    judge: LLMProvider, question: str, passages: Sequence[Passage], answer: str
) -> tuple[tuple[Claim, ...], str | None, bool]:
    """Return the claims, or what went wrong and whether it was a provider fault.

    ``JudgeQuotaError`` is not caught.
    """
    try:
        return judge_answer(judge, question, passages, answer).claims, None, False
    except JudgeQuotaError:
        raise
    except LLMError as error:
        return (), "llm_error", error.kind != "refusal"
    except JudgeParseError:
        return (), "parse_error", False


def _stored_passages(record: AnswerRecord, source: PassageSource) -> list[Passage]:
    """Read the retrieved passages again and check they are the texts that were used."""
    chunks = [
        RetrievedChunk(
            ref.kanun_no,
            ref.sira,
            tuple((ref.kanun_no, madde_no) for madde_no in ref.madde_nolar),
            ref.score,
        )
        for ref in record.passages
    ]
    try:
        texts = source.passages(chunks)
    except LookupError:
        raise RunError(f"{record.id}: a retrieved passage is no longer in the database") from None
    for ref, passage in zip(record.passages, texts, strict=True):
        if text_sha256(passage.text) != ref.text_sha256:
            raise RunError(f"{record.id}: a passage text differs from the one that was answered")
    return texts
