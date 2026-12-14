"""``exegesis`` command behaviour that needs no database, no network and no .env.

The database URL is malformed (an IPv6 host without its closing bracket), so
libpq rejects it while parsing, before any connection attempt.
"""

import json
import logging
from pathlib import Path

import pytest

from exegesis import cli

FAKE_PASSWORD = "FakePass-4f1c9e"
MALFORMED_URL = f"postgresql://exegesis:{FAKE_PASSWORD}@[::1/exegesis"


def write_manifest(path: Path) -> Path:
    entry = {
        "kanun_no": 4857,
        "kanun_adi": "İş Kanunu",
        "resmi_gazete_tarihi": "2003-06-10",
        "indirme_tarihi": "2026-12-02",
        "text_sha256": "0" * 64,
    }
    path.write_text(json.dumps({"sources": [entry]}), encoding="utf-8")
    return path


def test_exits_with_usage_error_without_traceback_when_database_url_missing(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.delenv(cli.DATABASE_URL_VARIABLE, raising=False)

    assert cli.main(["ingest"]) == cli.EXIT_USAGE_ERROR
    assert "error: EXEGESIS_DATABASE_URL is not set" in caplog.text
    captured = capsys.readouterr()
    assert "Traceback" not in caplog.text + captured.out + captured.err


def test_treats_empty_database_url_as_missing(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, "")

    assert cli.main(["ingest"]) == cli.EXIT_USAGE_ERROR
    assert "error: EXEGESIS_DATABASE_URL is not set" in caplog.text


def test_reports_manifest_error_before_connecting(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, MALFORMED_URL)
    missing = tmp_path / "missing.json"

    code = cli.main(["ingest", "--manifest", str(missing), "--raw-dir", str(tmp_path)])

    assert code == cli.EXIT_DATA_ERROR
    assert "error: " in caplog.text and "missing.json: cannot read file" in caplog.text
    assert FAKE_PASSWORD not in caplog.text
    assert "cannot connect" not in caplog.text


def test_hides_connection_details_when_database_cannot_be_reached(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv(cli.DATABASE_URL_VARIABLE, MALFORMED_URL)
    manifest = write_manifest(tmp_path / "sources.json")

    code = cli.main(["ingest", "--manifest", str(manifest), "--raw-dir", str(tmp_path)])

    assert code == cli.EXIT_STORAGE_ERROR
    assert "error: cannot connect to the database (ProgrammingError)" in caplog.text
    assert FAKE_PASSWORD not in caplog.text
    assert "::1" not in caplog.text and "exegesis:" not in caplog.text


def test_exits_with_usage_error_when_command_missing(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as excinfo:
        cli.main([])

    assert excinfo.value.code == cli.EXIT_USAGE_ERROR
    assert "the following arguments are required: command" in capsys.readouterr().err


@pytest.fixture(autouse=True)
def _log_errors(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO)


def test_chunking_defaults_to_article() -> None:
    assert cli._parser().parse_args(["ingest"]).chunking == "article"


def test_rejects_an_unknown_chunking_mode_with_usage_error() -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(["ingest", "--chunking", "semantic"])

    assert stop.value.code == cli.EXIT_USAGE_ERROR


def test_help_names_both_chunking_modes(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(["ingest", "--help"])

    assert stop.value.code == 0
    help_text = capsys.readouterr().out
    assert "--chunking" in help_text and "article" in help_text and "fixed" in help_text


@pytest.mark.parametrize("mode", ["article", "fixed"])
def test_accepts_both_chunking_modes_before_reading_the_database_url(
    mode: str, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.delenv(cli.DATABASE_URL_VARIABLE, raising=False)

    assert cli.main(["ingest", "--chunking", mode]) == cli.EXIT_USAGE_ERROR
    assert "error: EXEGESIS_DATABASE_URL is not set" in caplog.text


def test_embed_articles_is_off_by_default() -> None:
    assert cli._parser().parse_args(["ingest"]).embed_articles is False


def test_help_names_the_embed_articles_option(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as stop:
        cli.main(["ingest", "--help"])

    assert stop.value.code == 0
    assert "--embed-articles" in capsys.readouterr().out
