"""The JSON and Markdown reports of one retrieval eval run (spec.md FR-8).

The caller passes the commit and whether the tree is dirty: this layer never asks git.
"""

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

from exegesis.evaluation.retrieval_eval import QuestionResult, RetrievalReport
from exegesis.ingestion.ports import Embedder

# Why the numbers should be read with care; docs/eval/gold-set.md "Bilinen yanlılık".
_CHUNK_BIAS = {  # config -> what counting chunks does to its numbers
    "fixed": "Sabit boy bir parça birden çok maddeye değebildiği için A, "
    "Recall'da madde bazlı yapılandırmalara göre avantajlı görünebilir.",
    "article": "Sabit boy bir parça birden çok maddeye değebilirken madde bazlı bir parça "
    "tek maddeye değer; bu yüzden B, Recall'da A'ya göre dezavantajlı görünebilir. "
    "Uzun bir madde her iki yapılandırmada da ilk k'da birden çok yer tutabilir.",
    "hybrid": "C, B ile aynı madde bazlı parçaları arar; madde bazlı bir parça tek "
    "maddeye değdiği için C, Recall'da A'ya göre dezavantajlı görünebilir. "
    "Aynı maddenin birden çok parçası ilk k'da birden çok yer tutabilir.",
}
_BIAS_NOTE = (
    "`k` parça sayısıdır. {chunk_bias} "
    "n={n} küçük bir örneklemdir; küçük farklar anlamlı olmayabilir."
)
_HASH_NOTE = (
    "`gold_set_sha256` dosyanın ham baytlarındandır; git `core.autocrlf` satır sonlarını "
    "değiştirdiğinde aynı içerik başka bir makinede farklı özet verebilir."
)


class ReportError(RuntimeError):
    """The report files cannot be written."""


@dataclass(frozen=True, slots=True)
class EvalReport:
    """Everything a report says about one run."""

    config: str
    split: str
    k: int
    recall_at_5: float
    mrr_at_5: float
    measured_count: int
    unanswerable_count: int
    draft_count: int
    retriever: str
    embedding_model: str
    embedding_revision: str
    created_at: datetime
    commit: str
    dirty: bool
    gold_set_sha256: str
    questions: tuple[QuestionResult, ...]  # JSON only


def file_sha256(path: Path) -> str:
    """Return the SHA-256 of the file's raw bytes."""
    return sha256(path.read_bytes()).hexdigest()


def build_report(
    result: RetrievalReport,
    embedder: Embedder,
    *,
    config: str,
    retriever: str,
    gold_set_sha256: str,
    commit: str,
    dirty: bool,
    created_at: datetime,
) -> EvalReport:
    """Combine the metrics with their origin; reads only ``embedder.identity``."""
    identity = embedder.identity
    return EvalReport(
        config=config,
        split=",".join(sorted(result.measured_splits)),
        k=result.k,
        recall_at_5=result.recall,
        mrr_at_5=result.mrr,
        measured_count=result.measured_count,
        unanswerable_count=result.unanswerable_count,
        draft_count=result.draft_count,
        retriever=retriever,
        embedding_model=identity.model,
        embedding_revision=identity.revision,
        created_at=created_at.astimezone(UTC),
        commit=commit,
        dirty=dirty,
        gold_set_sha256=gold_set_sha256,
        questions=result.questions,
    )


def report_stem(report: EvalReport) -> str:
    """Return the file name of the report, without suffix."""
    timestamp = report.created_at.strftime("%Y%m%dT%H%M%SZ")
    return f"{report.config}-{report.split}-{timestamp}-{report.commit[:7]}"


def _created_at_text(report: EvalReport) -> str:
    return report.created_at.strftime("%Y-%m-%dT%H:%M:%SZ")


def _bias_note(report: EvalReport) -> str:
    return _BIAS_NOTE.format(chunk_bias=_CHUNK_BIAS[report.config], n=report.measured_count)


def render_json(report: EvalReport) -> str:
    """Return the report as a JSON document."""
    document = asdict(report)
    document["created_at"] = _created_at_text(report)
    document["bias_note"] = _bias_note(report)
    return json.dumps(document, ensure_ascii=False, indent=2) + "\n"


def render_markdown(report: EvalReport) -> str:
    """Return the report as a Markdown document."""
    return "\n".join(
        [
            f"# Retrieval eval: {report.config} ({report.split})",
            "",
            f"- config: {report.config}",
            f"- split: {report.split}",
            f"- k: {report.k}",
            f"- Recall@5: {report.recall_at_5:.4f}",
            f"- MRR@5: {report.mrr_at_5:.4f}",
            f"- measured_count: {report.measured_count}",
            f"- unanswerable_count: {report.unanswerable_count}",
            f"- draft_count: {report.draft_count}",
            f"- retriever: {report.retriever}",
            f"- embedding_model: {report.embedding_model}",
            f"- embedding_revision: {report.embedding_revision}",
            f"- created_at: {_created_at_text(report)}",
            f"- commit: {report.commit}",
            f"- dirty: {str(report.dirty).lower()}",
            f"- gold_set_sha256: {report.gold_set_sha256}",
            "",
            "## Dürüstlük notu",
            "",
            _bias_note(report),
            "",
            _HASH_NOTE,
            "",
        ]
    )


def _write_new(path: Path, text: str) -> None:
    # "x": a report of an earlier run is never overwritten.
    with path.open("x", encoding="utf-8") as file:
        file.write(text)


def write_report(report: EvalReport, out_dir: Path) -> tuple[Path, Path]:
    """Write both files to ``out_dir``; see ``write_pair``."""
    return write_pair(out_dir, report_stem(report), render_json(report), render_markdown(report))


def write_pair(out_dir: Path, stem: str, json_text: str, markdown_text: str) -> tuple[Path, Path]:
    """Write ``stem``.json and ``stem``.md without overwriting; return their paths.

    Raises ReportError if either file exists or cannot be written. If only the
    Markdown file fails, the JSON file stays and the message names it.
    """
    json_path, markdown_path = out_dir / f"{stem}.json", out_dir / f"{stem}.md"
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
        _write_new(json_path, json_text)
    except OSError as error:
        raise ReportError(f"cannot write {json_path}: {error}") from error
    try:
        _write_new(markdown_path, markdown_text)
    except OSError as error:
        raise ReportError(
            f"cannot write {markdown_path}: {error}; left behind: {json_path}"
        ) from error
    return json_path, markdown_path
