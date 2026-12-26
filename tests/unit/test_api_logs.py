import io
import json
import logging
import time
import warnings
from collections.abc import Iterator
from typing import Any

import pytest
import uvicorn

from exegesis.api.app import create_app
from exegesis.api.logs import configure_logging, request_id_var
from exegesis.masking import mask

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
        # Names with a prefix or suffix around the secret word.
        ("PGPASSWORD=hunter2", "hunter2"),
        ("SECRET_KEY=hunter2", "hunter2"),
        ("AWS_SECRET_ACCESS_KEY=abcd1234wxyz", "abcd1234wxyz"),  # gitleaks:allow
        ("clientSecret: hunter2", "hunter2"),
        ('{"accessToken": "hunter2"}', "hunter2"),
        # Credential headers, whatever the scheme is called.
        ("Authorization: Token hunter2", "hunter2"),
        ("Authorization: Digest hunter2", "hunter2"),
        ("Authorization: Custom-Scheme hunter2", "hunter2"),
        ("Authorization: ApiKey hunter2", "hunter2"),
        ("Proxy-Authorization: Negotiate hunter2", "hunter2"),
        ('{"authorization": "Token hunter2", "n": 1}', "hunter2"),
        ("X-Api-Key: hunter2", "hunter2"),
        ("ApiKey: hunter2", "hunter2"),
        ("Cookie: session=hunter2; theme=dark", "hunter2"),
        ("Set-Cookie: sid=hunter2; Path=/; HttpOnly", "hunter2"),
        # A secret word followed by a camelCase part or by a joined "key".
        ("secretKey=hunter2", "hunter2"),
        ("secretAccessKey=hunter2", "hunter2"),
        ("awsSecretAccessKey=hunter2", "hunter2"),
        ("tokenValue=hunter2", "hunter2"),
        ("passwordHash=hunter2", "hunter2"),
        ("SECRETKEY=hunter2", "hunter2"),
        ("secretkey=hunter2", "hunter2"),
        ("secretaccesskey=hunter2", "hunter2"),
        ("AWSSECRETACCESSKEY=hunter2", "hunter2"),
        # Dict and JSON forms of the credential headers.
        ("{'Authorization': 'Token hunter2'}", "hunter2"),
        ('{"Cookie": "session=hunter2"}', "hunter2"),
        ("{'Set-Cookie': 'sid=hunter2'}", "hunter2"),
    ],
)
def test_masks_secrets_and_personal_data(stream: io.StringIO, message: str, raw: str) -> None:
    logging.getLogger("exegesis.sample").info(message)

    (record,) = records(stream)

    assert raw not in record["message"]
    assert "[MASKED]" in record["message"]


@pytest.mark.parametrize("separator", ["=", ": "])
@pytest.mark.parametrize(
    "name",
    [
        "HTTP_AUTHORIZATION",
        "X-Authorization",
        "x_authorization",
        "proxy_authorization",
        "upstreamAuthorization",
        "HTTP_COOKIE",
    ],
)
def test_masks_a_credential_header_under_a_prefixed_name(
    stream: io.StringIO, name: str, separator: str
) -> None:
    logging.getLogger("exegesis.sample").info(f"{name}{separator}hunter2")

    (record,) = records(stream)

    assert "hunter2" not in record["message"]
    assert "[MASKED]" in record["message"]


@pytest.mark.parametrize(
    "text",
    [
        "max_tokens=512",
        "tokenizer=bge-m3",
        "TOKENIZER=bge-m3",
        "Tokenizer=bge-m3",
        "secretary=ali",
        "SECRETARY=ali",
        "secretkeeper=ali",
        "keyboard: us",
        "monkey=banana",
        "author: ali",
        "authorized: true",
        "Cookie policy: accepted",
        "cookies: 3 stored",
        "passport=U1234",
        "request_id=abc-123 status=200",
        "key=value",
    ],
)
def test_keeps_ordinary_lines_that_only_resemble_secret_names(
    stream: io.StringIO, text: str
) -> None:
    logging.getLogger("exegesis.sample").info(text)

    assert records(stream)[0]["message"] == text


@pytest.mark.parametrize(
    ("template", "masked"),
    [("{name}=hunter2", "{name}=[MASKED]"), ('"{name}": "hunter2"', '"{name}": [MASKED]')],
    ids=["eq", "json"],
)
@pytest.mark.parametrize(
    "name",
    [
        # Day 13 review O-1: a number, a plural or another spelling of a secret name.
        "password1",
        "passwords",
        "secret2",
        "token2",
        "pwd1",
        "private_key",
        "passphrase",
        "şifre",
        "sifre",
        # Extra names agreed on day 15.
        "tokens",
        "api_tokens",
        "access_tokens",
        "api_keys",
        "apikeys",
        "privateKey",
        "PRIVATE_KEY",
        "max_token2",
        "db_password1",
        "secrets",
        "ŞİFRE",
    ],
)
def test_masks_a_numbered_plural_or_turkish_secret_name(
    stream: io.StringIO, name: str, template: str, masked: str
) -> None:
    logging.getLogger("exegesis.sample").info(template.format(name=name))

    (record,) = records(stream)

    assert record["message"] == masked.format(name=name)


@pytest.mark.parametrize("template", ["{name}=512", '"{name}": 512'], ids=["eq", "json"])
@pytest.mark.parametrize(
    "name",
    [
        "max_tokens",
        "MAX_TOKENS",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "input_tokens",
        "output_tokens",
    ],
)
def test_keeps_a_token_count_name_unmasked(stream: io.StringIO, name: str, template: str) -> None:
    text = template.format(name=name)
    logging.getLogger("exegesis.sample").info(text)

    assert records(stream)[0]["message"] == text


@pytest.mark.parametrize(
    ("template", "masked"),
    [("{name}=hunter2", "{name}=[MASKED]"), ('"{name}": "hunter2"', '"{name}": [MASKED]')],
    ids=["eq", "json"],
)
@pytest.mark.parametrize(
    "name",
    ["max_tokens_secret", "total_tokens_password", "input_tokens_api_key"],
)
def test_masks_a_secret_name_that_starts_with_a_token_count_name(
    stream: io.StringIO, name: str, template: str, masked: str
) -> None:
    logging.getLogger("exegesis.sample").info(template.format(name=name))

    (record,) = records(stream)

    assert record["message"] == masked.format(name=name)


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


OMITTED_MESSAGE = "[message omitted: too long]"


def log_access(path: str) -> None:
    # The arguments uvicorn's HTTP protocol passes to the access logger.
    logging.getLogger("uvicorn.access").info(
        '%s - "%s %s HTTP/%s" %d', "203.0.113.7:5000", "GET", path, "1.1", 404
    )


def message_of_length(length: int) -> str:
    head = "password=hunter2 "
    return head + "a" * (length - len(head))


@pytest.mark.parametrize(
    "write",
    [
        lambda: logging.getLogger("exegesis.sample").info("a" * 64_000),
        lambda: log_access("/" + "a" * 64_000),
        lambda: warnings.warn("a" * 64_000, UserWarning, stacklevel=1),
    ],
    ids=["message", "access path", "warning"],
)
def test_a_64000_character_input_is_logged_in_under_a_second(
    stream: io.StringIO, write: Any
) -> None:
    start = time.perf_counter()
    write()
    elapsed = time.perf_counter() - start

    assert elapsed < 1
    assert len(records(stream)) == 1


def test_a_message_of_2048_characters_is_still_masked(stream: io.StringIO) -> None:
    logging.getLogger("exegesis.sample").info(message_of_length(2048))

    message = records(stream)[0]["message"]

    assert message.startswith("password=[MASKED] aaa")


def test_a_message_of_2049_characters_is_replaced_as_a_whole(stream: io.StringIO) -> None:
    logging.getLogger("exegesis.sample").info(message_of_length(2049))

    assert records(stream)[0]["message"] == OMITTED_MESSAGE


# Offsets put the secret at the start, across the 2048th character and far behind it.
@pytest.mark.parametrize("offset", [0, 2040, 5000], ids=["start", "across the limit", "behind"])
@pytest.mark.parametrize("source", ["message", "warning"])
def test_no_part_of_a_secret_in_a_long_message_is_written(
    stream: io.StringIO, offset: int, source: str
) -> None:
    text = " " * offset + "postgresql://app:Zq7Xw9Kp@localhost/db " + "a" * 3000

    if source == "message":
        logging.getLogger("exegesis.sample").info(text)
    else:
        warnings.warn(text, UserWarning, stacklevel=1)

    for part in ("Zq7X", "w9Kp", "postgresql"):
        assert part not in stream.getvalue()
    assert records(stream)[0]["message"] == OMITTED_MESSAGE


def test_an_access_path_of_1024_characters_is_written(stream: io.StringIO) -> None:
    path = "/" + "a" * 1023

    log_access(path)

    assert records(stream)[0]["message"] == f"GET {path} 404"


def test_a_longer_access_path_is_left_out_but_the_line_keeps_the_rest(
    stream: io.StringIO,
) -> None:
    token = request_id_var.set("long-path-1")
    try:
        log_access("/password=hunter2" + "a" * 1008)  # 1025 characters
    finally:
        request_id_var.reset(token)

    (record,) = records(stream)

    assert record["message"] == "GET [path omitted] 404"
    assert record["request_id"] == "long-path-1"
    assert "hunter2" not in stream.getvalue()


def test_a_long_query_string_does_not_hide_a_short_access_path(stream: io.StringIO) -> None:
    log_access("/ask?q=" + "a" * 5000)

    assert records(stream)[0]["message"] == "GET /ask 404"


def test_an_overlong_stack_frame_is_replaced_as_a_whole(stream: io.StringIO) -> None:
    filename = "password=hunter2 " + "a" * 64_000
    try:
        exec(compile("raise ValueError()", filename, "exec"))  # noqa: S102
    except ValueError:
        start = time.perf_counter()
        logging.getLogger("exegesis.sample").exception("failed")
        elapsed = time.perf_counter() - start

    assert elapsed < 1
    assert records(stream)[0]["exception"][0]["frames"][-1] == OMITTED_MESSAGE
    assert "hunter2" not in stream.getvalue()


@pytest.mark.parametrize(
    ("path", "logged"),
    [
        ("/ali%40example.com", "GET /[MASKED] 404"),
        ("/password%3Dhunter2", "GET /password=[MASKED] 404"),
        ("/password%253Dhunter2", "GET /password=[MASKED] 404"),
        ("/x%3Ftoken%3Dhunter2", "GET /x?token=[MASKED] 404"),
    ],
    ids=["e-mail", "password", "encoded twice", "encoded query separator"],
)
def test_a_percent_encoded_secret_in_an_access_path_is_masked(
    stream: io.StringIO, path: str, logged: str
) -> None:
    log_access(path)

    assert records(stream)[0]["message"] == logged
    assert "hunter2" not in stream.getvalue()
    assert "example" not in stream.getvalue()


@pytest.mark.parametrize("path", ["/a%20b", "/ask%2Fx", "/caf%C3%A9", "/a%0Ab%0Dc"])
def test_an_access_path_without_a_secret_is_logged_as_sent(stream: io.StringIO, path: str) -> None:
    log_access(path)

    assert records(stream)[0]["message"] == f"GET {path} 404"


@pytest.mark.parametrize("path", ["/a%0Ab%0Dc", "/password%3Dhunter2%20x%0Ainjected%0D%0Aline"])
def test_a_percent_encoded_line_break_in_an_access_path_stays_on_one_line(
    stream: io.StringIO, path: str
) -> None:
    log_access(path)

    assert len(stream.getvalue().splitlines()) == 1
    message = records(stream)[0]["message"]
    assert "\n" not in message
    assert "\r" not in message
    assert "%0A" in message
    assert "hunter2" not in message


def test_an_encoded_secret_inside_the_path_limit_is_masked(stream: io.StringIO) -> None:
    head = "/ali%40example.com"
    log_access(head + "a" * (1024 - len(head)))

    assert records(stream)[0]["message"] == "GET /[MASKED] 404"


def test_the_path_limit_counts_the_path_as_sent_not_as_decoded(stream: io.StringIO) -> None:
    log_access("/" + "%61" * 342)  # 1027 characters sent, 343 once decoded

    assert records(stream)[0]["message"] == "GET [path omitted] 404"


def test_a_deeply_encoded_path_is_logged_in_under_a_second(stream: io.StringIO) -> None:
    start = time.perf_counter()
    log_access("/" + "%25" * 341)
    log_access("/" + "%" + "25" * 400 + "41")
    elapsed = time.perf_counter() - start

    assert elapsed < 1
    assert len(records(stream)) == 2


def test_masks_only_the_credentials_of_a_url() -> None:
    url = "postgresql://app:hunter2@localhost:5432/exegesis"

    assert mask(url) == "postgresql://[MASKED]@localhost:5432/exegesis"


@pytest.mark.parametrize("name", ["password12", "secret10", "token123", "pwd99"])
def test_masks_a_secret_name_with_a_number_of_several_digits(name: str) -> None:
    assert mask(f"{name}=x") == f"{name}=[MASKED]"


def test_masks_a_bare_bearer_token_of_eight_characters_but_not_seven() -> None:
    assert mask("Bearer " + "a" * 8) == "Bearer [MASKED]"
    assert mask("Bearer " + "a" * 7) == "Bearer " + "a" * 7
