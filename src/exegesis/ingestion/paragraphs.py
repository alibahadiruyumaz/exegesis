"""Paragraph (fıkra) numbers of the text blocks of an article."""

import re

from exegesis.ingestion.parser import ParseError

# "(3) ...", also the range form "(2) ila (5) - ..." whose first number is used.
_PREFIX = re.compile(r"^\((?P<number>\d+)\) ")
# A block that is only an amendment note, such as "(Mülga: 20/6/2012-6331/37 md.)".
_MARKER = re.compile(r"^\([^()]*(?:Değişik|Ek|Mülga|İptal)[^()]*\)$")


def paragraph_numbers(paragraphs: tuple[str, ...]) -> tuple[int, ...]:
    """Return the paragraph number of each block, in order (ADR-0001, ADR-0006).

    If any block starts with "(n) ", numbers come from those prefixes: a block
    without a prefix belongs to the numbered paragraph before it, and leading
    blocks before the first prefix are paragraph 1. Gaps such as 1, 2, 6 are kept.

    If no block has a prefix, the 1-based position is used. A leading block that
    is only an amendment note does not take a position of its own: it shares
    paragraph 1 with the block after it. A note in any other position keeps its
    own number, because a repealed paragraph still occupies its number.

    Raises ParseError if a prefix number occurs twice.
    """
    prefixes = [_prefix_number(block) for block in paragraphs]
    if all(number is None for number in prefixes):
        return _by_position(paragraphs)
    return _by_prefix(prefixes)


def _prefix_number(block: str) -> int | None:
    match = _PREFIX.match(block)
    return int(match["number"]) if match else None


def _by_prefix(prefixes: list[int | None]) -> tuple[int, ...]:
    numbers: list[int] = []
    seen: set[int] = set()
    current = 1
    for number in prefixes:
        if number is not None:
            if number in seen:
                raise ParseError(f"paragraph prefix ({number}) occurs twice")
            seen.add(number)
            current = number
        numbers.append(current)
    return tuple(numbers)


def _by_position(paragraphs: tuple[str, ...]) -> tuple[int, ...]:
    count = len(paragraphs)
    if count > 1 and _MARKER.match(paragraphs[0]):
        return (1, *range(1, count))
    return tuple(range(1, count + 1))
