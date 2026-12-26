"""Connection errors must not leak connection details (no network, no database).

The URL below is malformed (an IPv6 host without its closing bracket), so libpq
rejects it while parsing, before any connection attempt.
"""

import inspect
import traceback

import psycopg
import pytest

from exegesis.infrastructure import postgres

FAKE_PASSWORD = "FakePass-4f1c9e"
MALFORMED_URL = f"postgresql://exegesis:{FAKE_PASSWORD}@[::1/exegesis"


def test_raw_driver_error_contains_password_when_url_is_malformed() -> None:
    """Precondition for test_hides_connection_details_when_connect_fails: without our
    wrapper the password leaks.

    Depends on libpq behaviour, not on our code: on a URI parse error libpq quotes
    the whole URI, password included, in its message (seen with psycopg 3.3.9,
    libpq 18.4). Kept on purpose: if a future libpq stops quoting the URI, this
    test fails and tells us test_hides_connection_details_when_connect_fails no
    longer proves anything against a real leak.
    """
    with pytest.raises(psycopg.Error) as excinfo:
        psycopg.connect(MALFORMED_URL)
    assert FAKE_PASSWORD in str(excinfo.value)


def test_connect_is_writable_unless_read_only_is_asked_for_by_name() -> None:
    parameter = inspect.signature(postgres.connect).parameters["read_only"]

    assert parameter.default is False
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY


@pytest.mark.parametrize("read_only", [False, True])
def test_hides_connection_details_when_connect_fails(read_only: bool) -> None:
    with pytest.raises(Exception) as excinfo:
        postgres.connect(MALFORMED_URL, read_only=read_only)
    error = excinfo.value
    rendered = "".join(traceback.format_exception(error))

    assert FAKE_PASSWORD not in str(error)
    assert FAKE_PASSWORD not in rendered
    assert "127.0.0.1" not in rendered and "::1" not in rendered
    assert "exegesis:" not in rendered
    assert type(error).__name__ == "StorageError"
    assert str(error) == "cannot connect to the database (ProgrammingError)"
    assert error.__cause__ is None
    assert error.__suppress_context__


def test_hides_connection_details_when_connect_for_question_fails() -> None:
    with pytest.raises(Exception) as excinfo:
        postgres.connect_for_question(MALFORMED_URL)
    error = excinfo.value

    assert FAKE_PASSWORD not in "".join(traceback.format_exception(error))
    assert type(error).__name__ == "StorageError"
    assert str(error) == "cannot connect to the database (ProgrammingError)"
