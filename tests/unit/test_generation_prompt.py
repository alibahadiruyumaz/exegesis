"""The request builder keeps the fixed instruction apart from user input (FR-5)."""

from exegesis.generation.models import Passage
from exegesis.generation.prompt import ALLOWED_LABELS_HEADING, SYSTEM_INSTRUCTION, build_request

QUESTION = "Kıdem tazminatı için asgari çalışma süresi nedir?"


def _passages() -> list[Passage]:
    return [
        Passage(kanun_no=4857, articles=((4857, "5/A"),), text="Birinci parçanın metni."),
        Passage(
            kanun_no=6502,
            articles=((6502, "Ek 1"), (6502, "Geçici 1")),
            text="İkinci parçanın metni.",
        ),
    ]


def test_question_never_appears_in_system_instruction() -> None:
    request = build_request(QUESTION, _passages())

    assert request.system == SYSTEM_INSTRUCTION
    assert QUESTION not in request.system


def test_system_instruction_does_not_change_with_the_input() -> None:
    first = build_request(QUESTION, _passages())
    second = build_request("Başka bir soru?", [])

    assert first.system == second.system


def test_user_part_carries_the_question_and_every_passage_text() -> None:
    request = build_request(QUESTION, _passages())

    assert QUESTION in request.user
    assert "Birinci parçanın metni." in request.user
    assert "İkinci parçanın metni." in request.user


def test_allowed_label_list_carries_the_canonical_labels_of_every_passage() -> None:
    passages = [
        Passage(kanun_no=4857, articles=((4857, "5/A"),), text="metin bir"),
        Passage(
            kanun_no=6502,
            articles=((6502, "Ek 1"), (6502, "Geçici 1")),
            text="metin iki",
        ),
    ]

    request = build_request(QUESTION, passages)

    assert ALLOWED_LABELS_HEADING in request.user
    allowed = request.user.split(ALLOWED_LABELS_HEADING, 1)[1]
    for label in ("5/A", "Ek 1", "Geçici 1"):
        assert label in allowed
    for kanun_no in ("4857", "6502"):
        assert kanun_no in allowed
