"""JSON log lines with masked secrets and no exception messages."""

import json
import logging
import re
import sys
import traceback
from contextlib import suppress
from contextvars import ContextVar
from datetime import UTC, datetime
from typing import Any, TextIO
from urllib.parse import unquote

MASK = "[MASKED]"
# The patterns below take quadratic time on long input, so longer text is never matched.
# It is replaced as a whole: a cut could leave part of a secret that no pattern matches.
MAX_MASKED_LENGTH = 2048
OMITTED_MESSAGE = "[message omitted: too long]"
MAX_PATH_LENGTH = 1024
OMITTED_PATH = "[path omitted]"
UVICORN_LOGGERS = ("uvicorn", "uvicorn.error", "uvicorn.access")

# The id of the request being handled; None outside a request.
request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

# Applied in order: a key's value is masked before the bare "Bearer x" form.
_SECRET_PATTERNS = (
    # Credentials in a URL: scheme://user:password@host
    (re.compile(r"://[^/\s]*@"), f"://{MASK}@"),
    # Credential headers: the whole value goes, whatever the scheme is called
    # ("Authorization: Token x", "Digest ...", a made-up scheme). Cookies hold session ids.
    (
        re.compile(
            r"(?i)((?:proxy-)?authorization[\"']?\s*[:=]\s*)(?:\"[^\"]*\"|'[^']*'|[^\r\n]+)"
        ),
        rf"\g<1>{MASK}",
    ),
    (
        re.compile(r"(?i)((?:set-)?cookie[\"']?\s*[:=]\s*)(?:\"[^\"]*\"|'[^']*'|[^\r\n]+)"),
        rf"\g<1>{MASK}",
    ),
    # password=..., "api_key": "...", PGPASSWORD=..., SECRET_KEY=..., clientSecret: ...
    # The secret word may sit inside a longer name. What follows it must be a clear new
    # word: _ or - and more, a camelCase part (upper case then lower case, matched
    # case-sensitively), or a joined "key" / "accesskey". So "secretKey", "secretkey" and
    # "token_x" are secret names, but "max_tokens", "tokenizer", "TOKENIZER" and
    # "secretary" are not.
    (
        re.compile(
            r"(?i)((?<![\w-])[\w-]*(?:password|passwd|pwd|parola|secret|token|api[_-]?key)"
            r"(?:[_-][\w-]*|(?-i:[A-Z][a-z]\w*)|(?:access)?key(?:[_-][\w-]*)?)?"
            r"[\"']?\s*[:=]\s*)(?:(?:bearer|basic)\s+)?"
            r"(?:\"[^\"]*\"|'[^']*'|[^\s,;&}]+)"
        ),
        rf"\g<1>{MASK}",
    ),
    (re.compile(r"(?i)\b(bearer)\s+[a-z0-9._~+/=-]{8,}"), rf"\g<1> {MASK}"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{8,}"), MASK),
    # Personal data: e-mail, Turkish mobile number, Turkish identity number.
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), MASK),
    (re.compile(r"(?<!\d)(?:\+90|0)[ -]?5\d{2}[ -]?\d{3}[ -]?\d{2}[ -]?\d{2}(?!\d)"), MASK),
    (re.compile(r"(?<!\d)[1-9]\d{10}(?!\d)"), MASK),
)


_CONTROL_CHARACTER = re.compile(r"[\x00-\x1f\x7f]")


def mask(text: str) -> str:
    """Replace secrets and personal data that have a recognisable shape.

    Text longer than ``MAX_MASKED_LENGTH`` is not searched; all of it is left out.
    """
    if len(text) > MAX_MASKED_LENGTH:
        return OMITTED_MESSAGE
    for pattern, replacement in _SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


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


def _exception_chain(error: BaseException | None) -> list[dict[str, Any]]:
    """Types and stack frames of an exception and its causes, without messages or source."""
    chain: list[dict[str, Any]] = []
    seen: set[int] = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        frames = traceback.extract_tb(error.__traceback__)
        chain.append(
            {
                "type": type(error).__name__,
                "frames": [
                    mask(f"{frame.filename}:{frame.lineno} in {frame.name}") for frame in frames
                ],
            }
        )
        if error.__cause__ is not None:
            error = error.__cause__
        else:
            error = None if error.__suppress_context__ else error.__context__
    return chain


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
            entry["exception"] = _exception_chain(record.exc_info[1])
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
