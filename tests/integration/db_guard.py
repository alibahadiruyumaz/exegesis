"""Refuse any test database URL that could point at a database with real data.

Pure functions: nothing here reads an environment variable or opens a
connection. Error messages never contain any part of a URL, and the accepted
URL is returned wrapped so that repr() and str() do not show it.
"""

import psycopg
from psycopg.conninfo import conninfo_to_dict

TEST_DATABASE_VARIABLE = "EXEGESIS_TEST_DATABASE_URL"
INGEST_DATABASE_VARIABLE = "EXEGESIS_DATABASE_URL"

# Host names that reach the same local server; compared as one host.
_LOOPBACK = frozenset({"localhost", "127.0.0.1", "::1"})
_LOOPBACK_NAME = "localhost"


class UnsafeTestDatabase(Exception):
    """The test database URL is missing or could reach a database with real data."""


class SecretUrl:
    """A connection URL whose value never appears in repr() or str()."""

    __slots__ = ("_value",)

    def __init__(self, value: str) -> None:
        self._value = value

    def reveal(self) -> str:
        return self._value

    def __repr__(self) -> str:
        return "SecretUrl('***')"

    __str__ = __repr__


def check_test_database(test_url: str | None, ingest_url: str | None) -> SecretUrl:
    """Return the test URL if it is safe to empty its tables, else raise.

    Raises UnsafeTestDatabase if the test URL is missing or empty, cannot be
    parsed, names no host, port or database, names a database whose name does
    not end in "_test", or points at the same host, port and database as the
    ingest URL. A set ingest URL must also name its host and port: libpq would
    otherwise fill them from PGHOST/PGPORT, which this check cannot see.
    """
    if not test_url:
        raise UnsafeTestDatabase(f"{TEST_DATABASE_VARIABLE} is not set")
    target = _target(test_url, TEST_DATABASE_VARIABLE)
    dbname = target[2]
    if not dbname:
        raise UnsafeTestDatabase(f"{TEST_DATABASE_VARIABLE} names no database")
    if not dbname.endswith("_test"):
        raise UnsafeTestDatabase("test database name must end with _test")
    if ingest_url and _target(ingest_url, INGEST_DATABASE_VARIABLE) == target:
        raise UnsafeTestDatabase(
            f"{TEST_DATABASE_VARIABLE} points at the same database as {INGEST_DATABASE_VARIABLE}"
        )
    return SecretUrl(test_url)


def _target(url: str, variable: str) -> tuple[str, str, str]:
    """Return (host, port, dbname); loopback names count as one host."""
    try:
        params = conninfo_to_dict(url)
    except psycopg.Error:
        # libpq's parse error can quote the URL, password included.
        raise UnsafeTestDatabase(f"{variable} cannot be parsed") from None
    host = str(params.get("host") or "")
    port = str(params.get("port") or "")
    if not host:
        raise UnsafeTestDatabase(f"{variable} names no host")
    if not port:
        raise UnsafeTestDatabase(f"{variable} names no port")
    dbname = str(params.get("dbname") or "")
    return (_LOOPBACK_NAME if host in _LOOPBACK else host, port, dbname)
