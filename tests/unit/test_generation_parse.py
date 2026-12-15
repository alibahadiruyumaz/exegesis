"""The reply parser accepts only the JSON contract and fails loudly on anything else."""

import json

import pytest

from exegesis.generation.models import CitedArticle
from exegesis.generation.parse import ReplyParseError, parse_model_reply


def _reply(**overrides: object) -> str:
    fields: dict[str, object] = {
        "answer": "Madde 17 uyarınca süre belirlenir.",
        "citations": [{"kanun_no": 4857, "madde_no": "17"}],
        "no_source": False,
    }
    fields.update(overrides)
    return json.dumps(fields)


def test_parses_answer_citations_and_no_source_flag() -> None:
    reply = parse_model_reply(_reply())

    assert reply.answer == "Madde 17 uyarınca süre belirlenir."
    assert reply.citations == (CitedArticle(kanun_no=4857, madde_no="17"),)
    assert reply.no_source is False


def test_parses_a_no_source_reply() -> None:
    reply = parse_model_reply(_reply(answer="", citations=[], no_source=True))

    assert reply.no_source is True
    assert reply.citations == ()


def test_rejects_text_that_is_not_json() -> None:
    with pytest.raises(ReplyParseError):
        parse_model_reply("Madde 17'ye bakınız.")


def test_rejects_json_that_is_not_an_object() -> None:
    with pytest.raises(ReplyParseError):
        parse_model_reply("[1, 2, 3]")


@pytest.mark.parametrize("missing", ["answer", "citations", "no_source"])
def test_rejects_a_reply_with_a_missing_field(missing: str) -> None:
    fields = json.loads(_reply())
    del fields[missing]

    with pytest.raises(ReplyParseError):
        parse_model_reply(json.dumps(fields))


def test_rejects_no_source_that_is_a_string() -> None:
    with pytest.raises(ReplyParseError):
        parse_model_reply(_reply(no_source="false"))


@pytest.mark.parametrize("citations", ["4857/17", {"kanun_no": 4857, "madde_no": "17"}])
def test_rejects_citations_that_is_not_a_list(citations: object) -> None:
    with pytest.raises(ReplyParseError):
        parse_model_reply(_reply(citations=citations))


@pytest.mark.parametrize(
    "citations",
    [
        ["4857/17"],
        [{"kanun_no": True, "madde_no": "17"}],
        [{"kanun_no": 4857, "madde_no": 17}],
    ],
)
def test_rejects_a_citation_that_is_not_well_formed(citations: object) -> None:
    with pytest.raises(ReplyParseError):
        parse_model_reply(_reply(citations=citations))


def test_rejects_a_citation_without_madde_no() -> None:
    with pytest.raises(ReplyParseError):
        parse_model_reply(_reply(citations=[{"kanun_no": 4857}]))


def test_rejects_a_citation_whose_kanun_no_is_a_string() -> None:
    with pytest.raises(ReplyParseError):
        parse_model_reply(_reply(citations=[{"kanun_no": "4857", "madde_no": "17"}]))


def test_rejects_an_answer_that_is_not_a_string() -> None:
    with pytest.raises(ReplyParseError):
        parse_model_reply(_reply(answer=42))
