"""The uncaught-error hook: what reaches stderr and the exit code, in a real process.

The subprocess tests run ``exegesis.cli.main`` (or the hook alone) in a fresh
interpreter, so they see the real ``sys.excepthook`` and the real exit status. The
URL below is a made-up connection string; the password is not a real credential.
"""

import json
import logging
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

from exegesis import uncaught
from exegesis.masking import MAX_MASKED_LENGTH, OMITTED_MESSAGE, exception_chain
from exegesis.uncaught import install_excepthook

PASSWORD = "Zq7-fake-pw"
HOST = "db.example.test"
DATABASE_URL = f"postgresql://exegesis:{PASSWORD}@{HOST}:5432/exegesis"
MESSAGE = "cannot reach"

# main() reads the URL from the environment, as in production; the unexpected error that
# escapes it quotes the URL in its message. Nothing in cli.py catches a RuntimeError.
CLI_RAISES = f"""
import os
import sys

from exegesis import cli


def explode(*args, **kwargs):
    raise RuntimeError("{MESSAGE} " + os.environ["EXEGESIS_DATABASE_URL"])


cli._ingest = explode
sys.exit(cli.main(["ingest"]))
"""


def run_script(
    tmp_path: Path,
    body: str,
    *,
    env: dict[str, str] | None = None,
    directory: str = "work",
) -> subprocess.CompletedProcess[str]:
    """Run ``body`` as a script in a fresh interpreter; the inherited EXEGESIS_* are dropped."""
    folder = tmp_path / directory
    folder.mkdir(exist_ok=True)
    script = folder / "run.py"
    script.write_text(textwrap.dedent(body), encoding="utf-8")
    environment = {k: v for k, v in os.environ.items() if not k.startswith("EXEGESIS_")}
    environment["PYTHONUTF8"] = "1"
    environment.update(env or {})
    return subprocess.run(
        [sys.executable, str(script)],
        cwd=tmp_path,
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=120,
        check=False,
    )


def with_database_url(tmp_path: Path, body: str, **kwargs: str) -> subprocess.CompletedProcess[str]:
    return run_script(tmp_path, body, env={"EXEGESIS_DATABASE_URL": DATABASE_URL}, **kwargs)


def assert_no_message(stderr: str) -> None:
    assert PASSWORD not in stderr
    assert HOST not in stderr
    assert MESSAGE not in stderr


# --- a real process -------------------------------------------------------------------


def test_cli_logs_an_uncaught_error_without_its_message_and_exits_1(tmp_path: Path) -> None:
    result = with_database_url(tmp_path, CLI_RAISES)

    assert result.returncode == 1
    assert result.stderr.startswith("uncaught error: RuntimeError | RuntimeError @ ")
    assert "Traceback" not in result.stderr
    assert_no_message(result.stderr)
    assert len(result.stderr.strip().splitlines()) == 1


def test_cli_names_the_cause_of_an_uncaught_error_but_not_its_message(tmp_path: Path) -> None:
    body = f"""
    import os
    import sys

    from exegesis import cli


    def explode(*args, **kwargs):
        try:
            raise ValueError("{MESSAGE} " + os.environ["EXEGESIS_DATABASE_URL"])
        except ValueError as inner:
            raise RuntimeError("outer") from inner


    cli._ingest = explode
    sys.exit(cli.main(["ingest"]))
    """

    result = with_database_url(tmp_path, body)

    assert result.returncode == 1
    assert result.stderr.startswith("uncaught error: RuntimeError <- ValueError | RuntimeError @ ")
    assert " | ValueError @ " in result.stderr
    assert "outer" not in result.stderr
    assert_no_message(result.stderr)


def test_cli_masks_a_secret_in_a_frame_path(tmp_path: Path) -> None:
    result = with_database_url(tmp_path, CLI_RAISES, directory="password=fake-dir-value")

    assert result.returncode == 1
    assert "fake-dir-value" not in result.stderr
    assert "[MASKED]" in result.stderr


def test_keyboard_interrupt_is_left_to_the_original_hook(tmp_path: Path) -> None:
    body = CLI_RAISES.replace("raise RuntimeError(", "raise KeyboardInterrupt(")

    result = with_database_url(tmp_path, body)

    assert result.returncode != 0
    assert "KeyboardInterrupt" in result.stderr
    assert "uncaught error" not in result.stderr


def test_handled_errors_keep_their_exit_code_and_are_not_reported_as_uncaught(
    tmp_path: Path,
) -> None:
    body = """
    import sys

    from exegesis import cli

    sys.exit(cli.main(["ingest"]))
    """

    result = run_script(tmp_path, body)

    assert result.returncode == 2
    assert "error: EXEGESIS_DATABASE_URL is not set" in result.stderr
    assert "uncaught" not in result.stderr


def test_a_failing_describe_leaves_one_line_with_the_type_name_and_exit_1(
    tmp_path: Path,
) -> None:
    body = CLI_RAISES.replace(
        "cli._ingest = explode",
        """from exegesis import uncaught


def broken(error):
    raise OSError("describe failed: " + str(error))


uncaught.describe = broken
cli._ingest = explode""",
    )

    result = with_database_url(tmp_path, body)

    assert result.returncode == 1
    assert result.stderr == "uncaught error: RuntimeError\n"


def test_a_broken_stderr_does_not_make_the_hook_raise(tmp_path: Path) -> None:
    trace = tmp_path / "stderr-writes.txt"
    body = f"""
    import sys

    from exegesis import cli, uncaught


    class BrokenStderr:
        def write(self, text):
            with open(r"{trace}", "a", encoding="utf-8") as handle:
                handle.write(text)
            raise OSError("stderr is gone")

        def flush(self):
            pass


    def explode(*args, **kwargs):
        raise RuntimeError("{MESSAGE} " + "x")


    def broken(error):
        raise OSError("describe failed")


    sys.stderr = BrokenStderr()
    uncaught.describe = broken
    cli._ingest = explode
    sys.exit(cli.main(["ingest"]))
    """

    result = run_script(tmp_path, body, env={"EXEGESIS_DATABASE_URL": DATABASE_URL})

    assert result.returncode == 1
    # Exactly the attempted fallback line: nothing from "Error in sys.excepthook".
    assert trace.read_text(encoding="utf-8") == "uncaught error: RuntimeError\n"


def test_the_hook_works_under_the_json_log_handler(tmp_path: Path) -> None:
    body = f"""
    from exegesis.api.logs import configure_logging
    from exegesis.uncaught import install_excepthook

    configure_logging()
    install_excepthook()
    raise RuntimeError("{MESSAGE} {DATABASE_URL}")
    """

    result = run_script(tmp_path, body)

    assert result.returncode == 1
    line = json.loads(result.stderr)
    assert line["level"] == "CRITICAL"
    assert line["message"].startswith("uncaught error: RuntimeError | RuntimeError @ ")
    assert_no_message(result.stderr)


# A cause chain and 40+ frames: about 6 KB of frames, three times what one log line may hold.
DEEP = f"""
from exegesis.api.logs import configure_logging
from exegesis.uncaught import install_excepthook


def level(depth):
    if depth == 0:
        raise ValueError("{MESSAGE} {DATABASE_URL}")
    level(depth - 1)


def run_deep():
    try:
        level(40)
    except ValueError as inner:
        raise RuntimeError("outer") from inner


configure_logging()
install_excepthook()
run_deep()
"""


def test_a_deep_stack_under_the_json_handler_keeps_the_types_and_the_raising_functions(
    tmp_path: Path,
) -> None:
    result = run_script(tmp_path, DEEP)

    assert result.returncode == 1
    message = json.loads(result.stderr)["message"]
    assert message != OMITTED_MESSAGE
    assert len(message) <= MAX_MASKED_LENGTH
    assert message.startswith("uncaught error: RuntimeError <- ValueError")
    assert " in run_deep" in message  # where the RuntimeError was raised
    assert " in level" in message  # where the ValueError was raised
    assert "omitted" in message
    assert_no_message(result.stderr)


# --- in this process ------------------------------------------------------------------


def raised(error: BaseException) -> tuple[type[BaseException], BaseException, object]:
    try:
        raise error
    except BaseException as caught:
        return type(caught), caught, caught.__traceback__


def test_installing_twice_keeps_the_first_hook() -> None:
    install_excepthook()
    first = sys.excepthook

    install_excepthook()

    assert sys.excepthook is first


def test_the_hook_logs_one_critical_record_with_the_type_and_no_message(
    caplog: pytest.LogCaptureFixture,
) -> None:
    install_excepthook()
    exc_type, error, trace = raised(RuntimeError(f"{MESSAGE} {DATABASE_URL}"))

    with caplog.at_level(logging.CRITICAL):
        sys.excepthook(exc_type, error, trace)  # type: ignore[arg-type]

    assert [record.levelno for record in caplog.records] == [logging.CRITICAL]
    assert caplog.records[0].getMessage().startswith("uncaught error: RuntimeError | ")
    assert_no_message(caplog.text)
    assert caplog.records[0].exc_info is None


def test_keyboard_interrupt_goes_to_the_hook_that_was_installed_before(
    caplog: pytest.LogCaptureFixture,
) -> None:
    seen: list[type[BaseException]] = []

    def original(exc_type: type[BaseException], error: BaseException, trace: object) -> None:
        seen.append(exc_type)

    sys.excepthook = original  # type: ignore[assignment]
    install_excepthook()

    with caplog.at_level(logging.CRITICAL):
        sys.excepthook(*raised(KeyboardInterrupt()))  # type: ignore[arg-type]
        sys.excepthook(*raised(RuntimeError("x")))  # type: ignore[arg-type]

    assert seen == [KeyboardInterrupt]
    assert len(caplog.records) == 1


def test_describe_lists_the_causes_after_the_error() -> None:
    try:
        try:
            raise ValueError("inner")
        except ValueError as inner:
            raise RuntimeError("outer") from inner
    except RuntimeError as error:
        text = uncaught.describe(error)

    assert text.startswith("uncaught error: RuntimeError <- ValueError | ")
    assert " | ValueError @ " in text
    assert "inner" not in text
    assert "outer" not in text


def deep_error(depth: int) -> BaseException:
    """A RuntimeError raised from a ValueError that came up through ``depth`` calls."""

    def level(remaining: int) -> None:
        if remaining == 0:
            raise ValueError("deep")
        level(remaining - 1)

    try:
        level(depth)
    except ValueError as inner:
        try:
            raise RuntimeError("outer") from inner
        except RuntimeError as outer:
            return outer
    raise AssertionError("unreachable")


@pytest.mark.parametrize("depth", [0, 5, 40, 400])
def test_describe_never_exceeds_the_log_limit(depth: int) -> None:
    assert len(uncaught.describe(deep_error(depth))) <= MAX_MASKED_LENGTH


def test_describe_drops_whole_frames_outermost_first_and_counts_them() -> None:
    error = deep_error(60)
    text = uncaught.describe(error)
    all_frames = exception_chain(error)[1]["frames"]  # the ValueError, outermost first

    section = next(part for part in text.split(" | ") if part.startswith("ValueError @ "))
    shown = section.removeprefix("ValueError @ ").split(" > ")
    marker = shown.pop(0)

    assert marker == f"... {len(all_frames) - len(shown)} omitted"
    assert 0 < len(shown) < len(all_frames)
    assert shown == all_frames[-len(shown) :]  # whole frames, the innermost ones


def test_describe_keeps_the_type_chain_whole_and_first() -> None:
    text = uncaught.describe(deep_error(60))

    assert text.startswith("uncaught error: RuntimeError <- ValueError | ")


def test_describe_shortens_an_absurdly_long_type_chain_by_whole_links() -> None:
    error: BaseException = ValueError("root")
    for number in range(500):
        try:
            raise RuntimeError(str(number)) from error
        except RuntimeError as caught:
            error = caught

    text = uncaught.describe(error)

    assert len(text) <= MAX_MASKED_LENGTH
    assert text.startswith("uncaught error: RuntimeError <- ")
    assert "omitted" in text
    assert text.split(" | ")[0].endswith("<- ValueError")  # the root cause is always named
