"""Parses the model's raw reply into a typed result (FR-5)."""

import json
from dataclasses import dataclass

from exegesis.generation.models import CitedArticle

# The same contract as a JSON schema, for providers that can constrain their output to it.
REPLY_SCHEMA: dict[str, object] = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "citations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"kanun_no": {"type": "integer"}, "madde_no": {"type": "string"}},
                "required": ["kanun_no", "madde_no"],
                "additionalProperties": False,
            },
        },
        "no_source": {"type": "boolean"},
    },
    "required": ["answer", "citations", "no_source"],
    "additionalProperties": False,
}


class ReplyParseError(ValueError):
    """The model's reply does not follow the JSON contract.

    The message names the broken field, never the reply text.
    """


@dataclass(frozen=True, slots=True)
class ParsedReply:
    """A reply that follows the contract. Citations are not validated yet."""

    answer: str
    citations: tuple[CitedArticle, ...]
    no_source: bool


def _require(data: dict[str, object], key: str) -> object:
    if key not in data:
        raise ReplyParseError(f"missing field: {key}")
    return data[key]


def _parse_citation(item: object) -> CitedArticle:
    if not isinstance(item, dict):
        raise ReplyParseError("citation is not an object")
    kanun_no = _require(item, "kanun_no")
    madde_no = _require(item, "madde_no")
    # bool is an int subclass in Python; a JSON true must not pass as a law number.
    if isinstance(kanun_no, bool) or not isinstance(kanun_no, int):
        raise ReplyParseError("citation kanun_no is not an integer")
    if not isinstance(madde_no, str):
        raise ReplyParseError("citation madde_no is not a string")
    return CitedArticle(kanun_no=kanun_no, madde_no=madde_no)


def parse_model_reply(text: str) -> ParsedReply:
    """Parse the reply JSON: ``answer`` (str), ``citations`` (list), ``no_source`` (bool).

    Each citation is ``{"kanun_no": int, "madde_no": str}``. All three top-level
    fields are required and have no default. ``no_source`` in particular is not
    assumed ``False`` when it is missing: a reply that does not say whether it
    found a source must not be taken as one that did. This differs from the Day 11
    plan, which implied a default; Ali approved the change.

    Raises ``ReplyParseError`` for text that is not JSON, JSON that is not an object,
    a missing field, or a field of the wrong type.
    """
    try:
        data: object = json.loads(text)
    except json.JSONDecodeError as error:
        raise ReplyParseError("reply is not valid JSON") from error
    if not isinstance(data, dict):
        raise ReplyParseError("reply is not a JSON object")
    answer = _require(data, "answer")
    citations = _require(data, "citations")
    no_source = _require(data, "no_source")
    if not isinstance(answer, str):
        raise ReplyParseError("answer is not a string")
    if not isinstance(no_source, bool):
        raise ReplyParseError("no_source is not a boolean")
    if not isinstance(citations, list):
        raise ReplyParseError("citations is not a list")
    return ParsedReply(
        answer=answer,
        citations=tuple(_parse_citation(item) for item in citations),
        no_source=no_source,
    )
