import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from exegesis.evaluation.gold_set import (
    ExpectedArticle,
    GoldItem,
    GoldSetError,
    Split,
    Status,
    Verification,
    load_gold_set,
)
from exegesis.evaluation.report import file_sha256

GOLD_SET = Path(__file__).parents[2] / "eval" / "gold_set.jsonl"
FROZEN_SHA256 = "2c9225594ea2a3171b089c14cb5970706f879436862a3e763abf98c3c219f0e3"


def _expected(**changes: Any) -> dict[str, Any]:
    return {"kanun_no": 4857, "madde_no": "15", "fikra_no": None} | changes


def _verification(**changes: Any) -> dict[str, Any]:
    draft = {"status": "draft", "verified_by": None, "verified_on": None, "note": None}
    return draft | changes


def _verified(**changes: Any) -> dict[str, Any]:
    values = {"status": "verified", "verified_by": "reviewer", "verified_on": "2026-12-08"}
    return _verification(**(values | changes))


def _item(**changes: Any) -> dict[str, Any]:
    item = {
        "id": "q001",
        "question": "Deneme süresi en fazla ne kadar olabilir?",
        "split": "dev",
        "answerable": True,
        "expected": [_expected()],
        "reference_answer": None,
        "verification": _verification(),
        "batch": "day-06",
    }
    return item | changes


def _unanswerable(**changes: Any) -> dict[str, Any]:
    return _item(**({"answerable": False, "expected": []} | changes))


def _write(tmp_path: Path, *lines: dict[str, Any] | str) -> Path:
    path = tmp_path / "gold_set.jsonl"
    texts = [
        line if isinstance(line, str) else json.dumps(line, ensure_ascii=False) for line in lines
    ]
    path.write_text("\n".join(texts) + "\n", encoding="utf-8")
    return path


def _assert_rejected(tmp_path: Path, line: dict[str, Any] | str, message: str) -> None:
    with pytest.raises(GoldSetError, match=message):
        load_gold_set(_write(tmp_path, line))


def test_loads_answerable_and_unanswerable_questions_in_file_order(tmp_path: Path) -> None:
    answerable = _item(
        expected=[_expected(fikra_no=1)], reference_answer="İki ay.", verification=_verified()
    )
    path = _write(tmp_path, answerable, "", _unanswerable(id="q002", split="test"))

    first, second = load_gold_set(path)

    assert first == GoldItem(
        id="q001",
        question="Deneme süresi en fazla ne kadar olabilir?",
        split=Split.DEV,
        answerable=True,
        expected=(ExpectedArticle(kanun_no=4857, madde_no="15", fikra_no=1),),
        reference_answer="İki ay.",
        verification=Verification(
            status=Status.VERIFIED,
            verified_by="reviewer",
            verified_on=date(2026, 12, 8),
            note=None,
        ),
        batch="day-06",
    )
    assert (second.id, second.split, second.expected) == ("q002", Split.TEST, ())


def test_accepts_two_paragraphs_of_the_same_article(tmp_path: Path) -> None:
    line = _item(expected=[_expected(fikra_no=1), _expected(fikra_no=2)])

    [item] = load_gold_set(_write(tmp_path, line))

    assert [entry.fikra_no for entry in item.expected] == [1, 2]


def test_accepts_verified_unanswerable_question_without_reference_answer(
    tmp_path: Path,
) -> None:
    [item] = load_gold_set(_write(tmp_path, _unanswerable(verification=_verified())))

    assert item.reference_answer is None


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("{not json", "not valid JSON"),
        ("[]", "item: expected an object"),
        ({k: v for k, v in _item().items() if k != "batch"}, "missing field 'batch'"),
        (_item(extra=1), "unknown field 'extra'"),
        (_item(verification={"status": "draft"}), "missing field 'verified_by'"),
        (_item(expected=[_expected(madde=1)]), "unknown field 'madde'"),
        (_item(expected={}), "expected: expected list"),
        (_item(answerable="true"), "answerable: expected bool"),
        (_item(expected=[_expected(kanun_no=True)]), "kanun_no: expected int"),
        (_item(expected=[_expected(fikra_no="1")]), "fikra_no: expected int"),
        (_item(id="q1"), "id: expected 'q' and three digits"),
        (_item(split="train"), "split: expected one of"),
        (_item(verification=_verification(status="done")), "status: expected one of"),
        (_item(verification=_verified(verified_on="08.12.2026")), "verified_on: expected"),
        (_item(verification=_verified(verified_on="20261208")), "verified_on: expected"),
        (_item(verification=_verification(note=1)), "note: expected str"),
    ],
)
def test_rejects_malformed_line(tmp_path: Path, line: dict[str, Any] | str, message: str) -> None:
    _assert_rejected(tmp_path, line, message)


@pytest.mark.parametrize(
    ("line", "message"),
    [
        (_item(question="  "), "question: must not be empty"),
        (_item(batch=""), "batch: must not be empty"),
        (_item(reference_answer=""), "reference_answer: must not be empty"),
        (_item(verification=_verified(verified_by=" ")), "verified_by: must not be empty"),
    ],
)
def test_rejects_empty_text(tmp_path: Path, line: dict[str, Any], message: str) -> None:
    _assert_rejected(tmp_path, line, message)


def test_rejects_empty_article_number(tmp_path: Path) -> None:
    _assert_rejected(
        tmp_path, _item(expected=[_expected(madde_no="")]), "madde_no: must not be empty"
    )


@pytest.mark.parametrize("fikra_no", [0, -1])
def test_rejects_paragraph_number_below_one(tmp_path: Path, fikra_no: int) -> None:
    line = _item(expected=[_expected(fikra_no=fikra_no)])

    _assert_rejected(tmp_path, line, "fikra_no: must be at least 1")


@pytest.mark.parametrize("line", [_item(expected=[]), _unanswerable(expected=[_expected()])])
def test_rejects_answerable_flag_that_contradicts_expected(
    tmp_path: Path, line: dict[str, Any]
) -> None:
    _assert_rejected(tmp_path, line, "answerable must be true exactly when")


def test_rejects_identical_expected_entry_listed_twice(tmp_path: Path) -> None:
    line = _item(expected=[_expected(), _expected()])

    _assert_rejected(tmp_path, line, "the same entry occurs twice")


def test_rejects_reference_answer_on_unanswerable_question(tmp_path: Path) -> None:
    line = _unanswerable(reference_answer="İki ay.")

    _assert_rejected(tmp_path, line, "unanswerable question must not have a reference_answer")


def test_rejects_verified_answerable_question_without_reference_answer(
    tmp_path: Path,
) -> None:
    line = _item(verification=_verified())

    _assert_rejected(tmp_path, line, "verified answerable question needs a reference_answer")


@pytest.mark.parametrize("missing", ["verified_by", "verified_on"])
def test_rejects_verified_question_without_verifier_or_date(tmp_path: Path, missing: str) -> None:
    line = _item(reference_answer="İki ay.", verification=_verified(**{missing: None}))

    _assert_rejected(tmp_path, line, "verified needs verified_by and verified_on")


def test_rejects_duplicate_id_and_names_the_line(tmp_path: Path) -> None:
    path = _write(tmp_path, _item(), _item())

    with pytest.raises(GoldSetError, match="line 2: id 'q001' occurs twice"):
        load_gold_set(path)


def test_reports_unreadable_file_as_gold_set_error(tmp_path: Path) -> None:
    with pytest.raises(GoldSetError, match="cannot read file"):
        load_gold_set(tmp_path / "missing.jsonl")


@pytest.mark.parametrize(
    ("pair", "repeated", "key"),
    [
        ('"split": "dev"', '"split": "test", "split": "dev"', "split"),
        ('"status": "draft"', '"status": "verified", "status": "draft"', "status"),
    ],
)
def test_rejects_duplicate_json_key_and_names_the_line(
    tmp_path: Path, pair: str, repeated: str, key: str
) -> None:
    line = json.dumps(_item()).replace(pair, repeated)
    path = _write(tmp_path, _item(id="q002"), line)

    with pytest.raises(GoldSetError, match=f"line 2: duplicate key '{key}'"):
        load_gold_set(path)


def test_repository_gold_set_matches_the_schema() -> None:
    path = Path(__file__).parents[2] / "eval" / "gold_set.jsonl"

    assert load_gold_set(path)


def assert_lf_line_endings(path: Path) -> None:
    assert b"\r" not in path.read_bytes(), f"{path}: CRLF found, see .gitattributes"


def assert_frozen_sha256(path: Path) -> None:
    assert file_sha256(path) == FROZEN_SHA256


def test_frozen_gold_set_has_lf_line_endings() -> None:
    assert_lf_line_endings(GOLD_SET)


def test_frozen_gold_set_matches_its_recorded_sha256() -> None:
    assert_frozen_sha256(GOLD_SET)
