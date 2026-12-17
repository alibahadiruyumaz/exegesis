"""Report an error that nothing caught, without its message, and let the process fail.

``install_excepthook`` replaces ``sys.excepthook``. The default hook prints the whole
traceback with the exception message, and the message can hold a secret (a connection
URL with its password, a value the user typed). This hook logs the exception types and
the masked stack frames only, in one line that does not depend on how the log handler
formats a record. The line never exceeds ``MAX_MASKED_LENGTH``: a longer message would be
replaced as a whole by the JSON log handler and the error type would be lost. It does not
set an exit code: after the hook returns, the interpreter exits with status 1.

Not covered: ``KeyboardInterrupt`` (the user stopped the program; the original hook
handles it), exceptions in threads (``threading.excepthook``; they do not end the
process) and errors raised before the hook is installed.
"""

import logging
import sys
import types
from contextlib import suppress
from typing import Any

from exegesis.masking import MAX_MASKED_LENGTH, exception_chain

logger = logging.getLogger(__name__)

_MARKER = "_exegesis_uncaught_hook"

_PREFIX = "uncaught error: "
_TYPES_SEPARATOR = " <- "
_SECTION_SEPARATOR = " | "
_FRAME_SEPARATOR = " > "


def describe(error: BaseException) -> str:
    """One line of at most ``MAX_MASKED_LENGTH`` characters, without the message.

    ``uncaught error: A <- B | A @ frames | B @ frames``: the types of the error and of its
    causes (each is the cause or context of the one before it), always first, then the
    masked frames of each. If the frames do not fit, whole frames are dropped, the
    outermost first, so the frames where the error was raised stay; the dropped ones are
    counted (``... 12 omitted``). A frame is never cut. A chain of types too long for
    one line is shortened by whole links (``A <- ... 498 omitted <- Z``).
    """
    links = exception_chain(error)
    names = [link["type"] for link in links]
    head = _PREFIX + _type_chain(names, MAX_MASKED_LENGTH - len(_PREFIX))
    return head + _frame_sections(links, MAX_MASKED_LENGTH - len(head))


def _type_chain(names: list[str], room: int) -> str:
    full = _TYPES_SEPARATOR.join(names)
    if len(full) <= room or len(names) <= 2:
        return full[:room]  # the cut only happens for a type name of absurd length
    middle = f"... {len(names) - 2} omitted"
    return _TYPES_SEPARATOR.join([names[0], middle, names[-1]])[:room]


def _frame_sections(links: list[dict[str, Any]], budget: int) -> str:
    """``" | A @ frames"`` for as many links as fit, each frame whole, at most ``budget`` long."""
    frames = [link["frames"] for link in links]
    names = [link["type"] for link in links]

    def section(index: int, kept: int) -> str:
        total = len(frames[index])
        if total == 0:
            return ""
        omitted = [f"... {total - kept} omitted"] if kept < total else []
        shown = frames[index][total - kept :]
        return f"{_SECTION_SEPARATOR}{names[index]} @ {_FRAME_SEPARATOR.join(omitted + shown)}"

    kept = [0] * len(links)
    text = [""] * len(links)
    used = 0
    open_links: list[int] = []
    for index in range(len(links)):
        baseline = section(index, 0)
        if used + len(baseline) > budget:
            break
        text[index] = baseline
        used += len(baseline)
        open_links.append(index)

    # Round r gives every link its r-th innermost frame, so each link keeps the frames
    # nearest to where it was raised; a link is closed at the first frame that does not fit.
    while open_links:
        still_open = []
        for index in open_links:
            if kept[index] == len(frames[index]):
                continue
            grown = section(index, kept[index] + 1)
            if used - len(text[index]) + len(grown) > budget:
                continue
            used += len(grown) - len(text[index])
            text[index] = grown
            kept[index] += 1
            still_open.append(index)
        open_links = still_open
    return "".join(text)


def install_excepthook() -> None:
    """Make ``sys.excepthook`` log uncaught errors safely; calling it again does nothing."""
    previous = sys.excepthook
    if getattr(previous, _MARKER, False):
        return

    def hook(
        exc_type: type[BaseException],
        error: BaseException,
        traceback: types.TracebackType | None,
    ) -> None:
        if issubclass(exc_type, KeyboardInterrupt):
            previous(exc_type, error, traceback)
            return
        try:
            logger.critical(describe(error))
        except BaseException:
            # A hook that fails makes Python print the original traceback, message included.
            _write_fallback(error)

    setattr(hook, _MARKER, True)
    sys.excepthook = hook


def _write_fallback(error: BaseException) -> None:
    """The error's type name on stderr; no logging, no masking, nothing that can fail loudly."""
    with suppress(BaseException):
        sys.stderr.write(f"uncaught error: {type(error).__name__}\n")
