"""The test database guard (tests/integration/db_guard.py): no database, no network."""

import traceback

import pytest
from integration.db_guard import SecretUrl, UnsafeTestDatabase, check_test_database

FAKE_PASSWORD = "FakePass-4f1c9e"
TEST_URL = f"postgresql://exegesis:{FAKE_PASSWORD}@127.0.0.1:5432/exegesis_test"


@pytest.mark.parametrize("test_url", [None, ""])
def test_refuses_when_test_database_url_missing(test_url: str | None) -> None:
    with pytest.raises(UnsafeTestDatabase, match="EXEGESIS_TEST_DATABASE_URL is not set"):
        check_test_database(test_url, None)


def test_refuses_test_database_when_url_has_no_dbname() -> None:
    with pytest.raises(UnsafeTestDatabase, match="names no database"):
        check_test_database(f"postgresql://exegesis:{FAKE_PASSWORD}@127.0.0.1:5432", None)


@pytest.mark.parametrize(
    ("authority", "message"),
    [
        ("", "names no host"),
        (":5432", "names no host"),
        ("127.0.0.1", "names no port"),
    ],
)
@pytest.mark.parametrize(
    ("variable", "dbname"),
    [("EXEGESIS_TEST_DATABASE_URL", "exegesis_test"), ("EXEGESIS_DATABASE_URL", "exegesis")],
)
def test_refuses_url_without_host_or_port(
    authority: str, message: str, variable: str, dbname: str
) -> None:
    url = f"postgresql://exegesis:{FAKE_PASSWORD}@{authority}/{dbname}"
    test_url, ingest_url = (
        (url, None) if variable == "EXEGESIS_TEST_DATABASE_URL" else (TEST_URL, url)
    )
    with pytest.raises(UnsafeTestDatabase) as excinfo:
        check_test_database(test_url, ingest_url)
    rendered = "".join(traceback.format_exception(excinfo.value))

    assert f"{variable} {message}" in rendered
    assert FAKE_PASSWORD not in rendered


def test_refuses_test_database_when_name_lacks_test_suffix() -> None:
    url = f"postgresql://exegesis:{FAKE_PASSWORD}@127.0.0.1:5432/exegesis"
    with pytest.raises(UnsafeTestDatabase, match="must end with _test"):
        check_test_database(url, None)


def test_refuses_test_database_when_it_equals_ingest_database() -> None:
    ingest_url = "postgresql://exegesis:OtherPass@127.0.0.1:5432/exegesis_test"
    with pytest.raises(UnsafeTestDatabase, match="same database as EXEGESIS_DATABASE_URL"):
        check_test_database(TEST_URL, ingest_url)


@pytest.mark.parametrize(
    ("test_host", "ingest_host"),
    [
        ("localhost:5432", "127.0.0.1:5432"),
        ("127.0.0.1:5432", "[::1]:5432"),
        ("[::1]:5432", "localhost:5432"),
        ("localhost:5432", "[::1]:5432"),
    ],
)
def test_treats_localhost_and_loopback_addresses_as_same_host(
    test_host: str, ingest_host: str
) -> None:
    test_url = f"postgresql://exegesis:{FAKE_PASSWORD}@{test_host}/exegesis_test"
    ingest_url = f"postgresql://exegesis:OtherPass@{ingest_host}/exegesis_test"
    with pytest.raises(UnsafeTestDatabase, match="same database"):
        check_test_database(test_url, ingest_url)


@pytest.mark.parametrize("variable", ["EXEGESIS_TEST_DATABASE_URL", "EXEGESIS_DATABASE_URL"])
def test_hides_password_when_url_is_malformed(variable: str) -> None:
    malformed = f"postgresql://exegesis:{FAKE_PASSWORD}@[::1/exegesis_test"
    test_url, ingest_url = (
        (malformed, None) if variable == "EXEGESIS_TEST_DATABASE_URL" else (TEST_URL, malformed)
    )
    with pytest.raises(UnsafeTestDatabase) as excinfo:
        check_test_database(test_url, ingest_url)
    rendered = "".join(traceback.format_exception(excinfo.value))

    assert f"{variable} cannot be parsed" in rendered
    assert FAKE_PASSWORD not in rendered
    assert excinfo.value.__cause__ is None


@pytest.mark.parametrize(
    "ingest_url",
    [None, "", "postgresql://exegesis:OtherPass@127.0.0.1:5432/exegesis"],
)
def test_accepts_test_database_when_ingest_database_differs_or_is_missing(
    ingest_url: str | None,
) -> None:
    accepted = check_test_database(TEST_URL, ingest_url)

    assert isinstance(accepted, SecretUrl)


def test_accepts_host_and_port_given_as_query_parameters() -> None:
    url = f"postgresql://exegesis:{FAKE_PASSWORD}@/exegesis_test?host=127.0.0.1&port=5432"

    accepted = check_test_database(url, None)

    assert isinstance(accepted, SecretUrl)


def test_hides_url_in_repr_and_str_of_accepted_url() -> None:
    accepted = check_test_database(TEST_URL, None)

    assert repr(accepted) == "SecretUrl('***')" and str(accepted) == "SecretUrl('***')"
    assert FAKE_PASSWORD not in repr(accepted) + str(accepted)
