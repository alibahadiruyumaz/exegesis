"""JSON log lines with masked secrets and no exception messages."""

import json
import logging
import re
import sys
from contextlib import suppress
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any, TextIO
from urllib.parse import unquote

from exegesis.masking import exception_chain, mask

MAX_PATH_LENGTH = 1024
OMITTED_PATH = "[path omitted]"
UVICORN_LOGGERS = ("uvicorn", "uvicorn.error", "uvicorn.access")

# The id of the request being handled; None outside a request.
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

_CONTROL_CHARACTER = re.compile(r"[\x00-\x1f\x7f]")


def _without_exceptions(value: object) -> object:
    """``value`` with every exception in it, containers included, reduced to its type."""
    if isinstance(value, BaseException):
        return type(value).__name__
    if isinstance(value, list):
        return [_without_exceptions(item) for item in value]
    if isinstance(value, tuple):
        return tuple(_without_exceptions(item) for item in value)
    if isinstance(value, dict):
        return {_without_exceptions(k): _without_exceptions(v) for k, v in value.items()}
    return value


def _path_for_log(path: str) -> str:
    """``path`` as sent, or, if it hides a secret once decoded, the masked decoded path.

    The patterns do not know that ``%40`` is ``@``. A line break in the masked text stays
    percent-encoded, so the log line cannot be split.
    """
    decoded = path
    while (step := unquote(decoded)) != decoded:  # %2540 is %40 is @
        decoded = step
    masked = mask(decoded)
    if masked == decoded:
        return path
    return _CONTROL_CHARACTER.sub(lambda found: f"%{ord(found.group()):02X}", masked)


def _message(record: logging.LogRecord) -> str:
    """The formatted message, with every exception object reduced to its type."""
    if record.name == "uvicorn.access" and isinstance(record.args, tuple) and len(record.args) == 5:
        _, method, path, _, status = record.args
        # The client address and the query string are left out on purpose.
        path = str(path).split("?", 1)[0]
        path = OMITTED_PATH if len(path) > MAX_PATH_LENGTH else _path_for_log(path)
        return f"{method} {path} {status}"

    text = str(_without_exceptions(record.msg))
    if record.args:
        # logging passes a tuple, or the dict itself when it is the only argument.
        text = text % _without_exceptions(record.args)
    if "Traceback (most recent call last)" in text:
        return "[traceback removed]"
    return text


def _request_fields() -> dict[str, str]:
    request_id = request_id_var.get()
    return {} if request_id is None else {"request_id": request_id}


class JsonFormatter(logging.Formatter):
    """One JSON object per record."""

    def format(self, record: logging.LogRecord) -> str:
        entry: dict[str, Any] = {
            "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": mask(_message(record)),
            **_request_fields(),
        }
        if record.exc_info and record.exc_info[1] is not None:
            entry["exception"] = exception_chain(record.exc_info[1])
        return json.dumps(entry)


class JsonHandler(logging.StreamHandler[TextIO]):
    """A stream handler whose failures do not print the record that caused them."""

    def __init__(self, stream: TextIO | None = None) -> None:
        super().__init__(stream)
        self.setFormatter(JsonFormatter())

    def handleError(self, record: logging.LogRecord) -> None:
        # The default prints the message, the arguments and the exception text to stderr.
        line = json.dumps(
            {
                "time": datetime.fromtimestamp(record.created, UTC).isoformat(),
                "level": "ERROR",
                "logger": record.name,
                "message": "log record could not be formatted",
                "error": type(sys.exc_info()[1]).__name__,
                **_request_fields(),
            }
        )
        # As in the standard library: if the stream itself is broken there is nowhere to report.
        with suppress(OSError, ValueError):
            self.stream.write(line + self.terminator)
            self.flush()


def configure_logging(stream: TextIO | None = None) -> None:
    """Send log records, uvicorn's and warnings included, to one JSON handler (default: stderr).

    Call it after uvicorn has configured logging, i.e. from the module uvicorn imports,
    or run uvicorn with ``log_config=None``. A later uvicorn configuration replaces this one.
    """
    root = logging.getLogger()
    root.handlers = [JsonHandler(stream)]
    root.setLevel(logging.INFO)
    logging.captureWarnings(True)
    for name in UVICORN_LOGGERS:
        logger = logging.getLogger(name)
        logger.handlers = []
        logger.propagate = True
