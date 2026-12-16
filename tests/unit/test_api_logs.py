import io
import json
import logging
import warnings
from collections.abc import Iterator
from typing import Any

import pytest
import uvicorn

from exegesis.api.app import create_app
from exegesis.api.logs import configure_logging

UVICORN_LOGGERS = ("uvicorn", "uvicorn.error", "uvicorn.access")
MARKER = "QUESTION-MARKER-7f3a"
FAKE_KEY = "sk-" + "a" * 20


@pytest.fixture(autouse=True)
def restore_logging() -> Iterator[None]:
    loggers = [logging.getLogger(name) for name in ("", *UVICORN_LOGGERS)]
    saved = [(list(item.handlers), item.level, item.propagate) for item in loggers]
    yield
    logging.captureWarnings(False)
    for item, (handlers, level, propagate) in zip(loggers, saved, strict=True):
        item.handlers = handlers
        item.setLevel(level)
        item.propagate = propagate


@pytest.fixture
def stream(capsys: pytest.CaptureFixture[str]) -> io.StringIO:
    # Same order as a real run: uvicorn configures logging, then the app is set up.
    # capsys comes first so uvicorn's own handlers would write to the captured streams.
    uvicorn.Config(create_app())
    output = io.StringIO()
    configure_logging(output)
    return output


def records(stream: io.StringIO) -> list[dict[str, Any]]:
    return [json.loads(line) for line in stream.getvalue().splitlines()]


def test_writes_one_json_object_per_log_line(stream: io.StringIO) -> None:
    logging.getLogger("exegesis.sample").info("first\nstill %s", "first")
    logging.getLogger("exegesis.sample").warning("second")

    first, second = records(stream)

    assert first["level"] == "INFO"
    assert first["logger"] == "exegesis.sample"
    assert first["message"] == "first\nstill first"
    assert first["time"].endswith("+00:00")
    assert second["level"] == "WARNING"


@pytest.mark.parametrize(
    ("message", "raw"),
    [
        ("postgresql://app:hunter2@localhost:5432/exegesis", "hunter2"),
        ("postgresql://app:hun@ter2@localhost/exegesis", "ter2"),
        (f"key is {FAKE_KEY}", FAKE_KEY),
        ("Bearer " + "b" * 20, "b" * 20),
        ("Authorization: Basic " + "c" * 12, "c" * 12),
        ("password=hunter2 accepted", "hunter2"),
        ('{"api_key": "hunter2"}', "hunter2"),
        ("EXEGESIS_LLM_API_KEY=hunter2", "hunter2"),
        ("access_token=hunter2&x=1", "hunter2"),
        ("parola: hunter2", "hunter2"),
        ("mail from someone@example.com", "someone@example.com"),
        ("identity 10000000146 given", "10000000146"),
        ("phone 0532 123 45 67", "123 45 67"),
        ("phone +905321234567", "5321234567"),
    ],
)
def test_masks_secrets_and_personal_data(stream: io.StringIO, message: str, raw: str) -> None:
    logging.getLogger("exegesis.sample").info(message)

    (record,) = records(stream)

    assert raw not in record["message"]
    assert "[MASKED]" in record["message"]


def test_keeps_ordinary_text_unmasked(stream: io.StringIO) -> None:
    text = "4857 sayılı Kanun madde 17: 14 gün, max_tokens=512, 2026-12-16"

    logging.getLogger("exegesis.sample").info(text)

    assert records(stream)[0]["message"] == text


@pytest.mark.parametrize("name", UVICORN_LOGGERS[:2])
def test_uvicorn_logs_are_only_masked_json(
    stream: io.StringIO, capsys: pytest.CaptureFixture[str], name: str
) -> None:
    logging.getLogger(name).warning("from %s password=hunter2", "uvicorn")

    (record,) = records(stream)

    assert record["logger"] == name
    assert record["message"] == "from uvicorn password=[MASKED]"
    # No second, unmasked copy from a handler uvicorn installed.
    assert capsys.readouterr() == ("", "")


def test_access_log_has_no_query_string_or_client_address(
    stream: io.StringIO, capsys: pytest.CaptureFixture[str]
) -> None:
    # The arguments uvicorn's HTTP protocol passes to the access logger.
    logging.getLogger("uvicorn.access").info(
        '%s - "%s %s HTTP/%s" %d', "203.0.113.7:5000", "GET", f"/ask?q={MARKER}", "1.1", 200
    )

    (record,) = records(stream)

    assert record["message"] == "GET /ask 200"
    assert MARKER not in stream.getvalue()
    assert "203.0.113.7" not in stream.getvalue()
    assert capsys.readouterr() == ("", "")


def _raise_chained() -> None:
    try:
        raise KeyError(MARKER)
    except KeyError as error:
        raise RuntimeError(f"{MARKER} {FAKE_KEY}") from error


def _raise_while_handling() -> None:
    try:
        raise KeyError(MARKER)
    except KeyError:
        raise RuntimeError(MARKER)  # noqa: B904 - the implicit chain is under test


@pytest.mark.parametrize("name", ["exegesis.sample", "uvicorn.error"])
@pytest.mark.parametrize("failing", [_raise_chained, _raise_while_handling])
def test_exception_log_has_types_and_frames_but_no_message(
    stream: io.StringIO, name: str, failing: Any
) -> None:
    try:
        failing()
    except RuntimeError:
        logging.getLogger(name).exception("request failed")

    (record,) = records(stream)

    assert [item["type"] for item in record["exception"]] == ["RuntimeError", "KeyError"]
    assert failing.__name__ in record["exception"][0]["frames"][-1]
    assert "test_api_logs.py" in record["exception"][0]["frames"][-1]
    assert MARKER not in stream.getvalue()
    assert FAKE_KEY not in stream.getvalue()


def test_exception_log_leaves_out_a_suppressed_context(stream: io.StringIO) -> None:
    try:
        try:
            raise KeyError(MARKER)
        except KeyError:
            raise RuntimeError(MARKER) from None
    except RuntimeError:
        logging.getLogger("exegesis.sample").exception("request failed")

    assert [item["type"] for item in records(stream)[0]["exception"]] == ["RuntimeError"]


def test_exception_passed_to_a_log_call_is_reduced_to_its_type(stream: io.StringIO) -> None:
    logger = logging.getLogger("exegesis.sample")
    error = ValueError(MARKER)

    logger.error("failed: %s", error)
    logger.error("failed: %(cause)s", {"cause": error})
    logger.error(error)

    assert [record["message"] for record in records(stream)] == [
        "failed: ValueError",
        "failed: ValueError",
        "ValueError",
    ]


def test_traceback_text_logged_as_a_message_is_dropped(stream: io.StringIO) -> None:
    # Starlette reports a failed startup by sending the formatted traceback as a string.
    logging.getLogger("uvicorn.error").error(
        f"Traceback (most recent call last):\n  File x\nRuntimeError: {MARKER}\n"
    )

    assert records(stream)[0]["message"] == "[traceback removed]"


def only_our_handler() -> None:
    # pytest adds its own handlers for the test call; they raise on a badly formatted
    # record, which a real run does not have.
    del logging.getLogger().handlers[1:]


def test_a_record_that_cannot_be_formatted_becomes_a_safe_line(
    stream: io.StringIO, capsys: pytest.CaptureFixture[str]
) -> None:
    only_our_handler()
    secret = "hunter2"

    logging.getLogger("exegesis.sample").error("password=%s code=%d", secret, ValueError(MARKER))

    (record,) = records(stream)
    assert record["logger"] == "exegesis.sample"
    assert record["level"] == "ERROR"
    assert record["message"] == "log record could not be formatted"
    assert record["error"] == "TypeError"
    written = stream.getvalue() + "".join(capsys.readouterr())
    assert secret not in written
    assert MARKER not in written


def test_a_closed_log_stream_does_not_break_the_caller(
    stream: io.StringIO, capsys: pytest.CaptureFixture[str]
) -> None:
    only_our_handler()
    stream.close()

    logging.getLogger("exegesis.sample").error("password=%s", "hunter2")

    assert capsys.readouterr() == ("", "")


def test_warnings_are_written_by_the_json_handler(
    stream: io.StringIO, capsys: pytest.CaptureFixture[str]
) -> None:
    warnings.warn("password=hunter2 is deprecated", UserWarning, stacklevel=1)

    (record,) = records(stream)

    assert record["logger"] == "py.warnings"
    assert record["level"] == "WARNING"
    assert "UserWarning: password=[MASKED]" in record["message"]
    assert "hunter2" not in stream.getvalue()
    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize(
    "container",
    [
        lambda error: [error],
        lambda error: (error,),
        lambda error: {"cause": error},
        lambda error: {error: "cause"},
        lambda error: [{"causes": (error,)}],
    ],
    ids=["list", "tuple", "dict value", "dict key", "nested"],
)
def test_exception_inside_a_container_argument_is_reduced_to_its_type(
    stream: io.StringIO, container: Any
) -> None:
    logger = logging.getLogger("exegesis.sample")
    value = container(ValueError(MARKER))

    logger.error("failed: %s %s", value, 1)
    logger.error("failed: %s", value)
    logger.error(value)

    assert len(records(stream)) == 3
    for record in records(stream):
        assert "ValueError" in record["message"]
        assert MARKER not in record["message"]
