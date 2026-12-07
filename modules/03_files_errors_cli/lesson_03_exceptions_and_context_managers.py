"""Lesson 3 -- exceptions: hierarchies, `raise ... from`, and context managers.

uv run python modules/03_files_errors_cli/lesson_03_exceptions_and_context_managers.py
"""

import json
from collections.abc import Iterator
from contextlib import contextmanager, suppress

from academy.runner import header, note, run, step


class AppError(Exception):
    """Base class for every error WE raise on purpose. Callers can catch this one type."""


class ConfigError(AppError):
    """A setting is missing or invalid."""


def load_config(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        # `from exc` links the original error as __cause__: nothing is lost, the message is friendly.
        raise ConfigError(f"config is not valid JSON (line {exc.lineno})") from exc


@contextmanager
def stage(name: str) -> Iterator[None]:
    """A context manager in 8 lines: everything before `yield` is __enter__, after is __exit__."""
    print(f"    [{name}] start")
    try:
        yield
    except Exception as exc:
        print(f"    [{name}] failed: {type(exc).__name__}")
        raise  # a bare raise re-raises the SAME exception with its traceback
    else:
        print(f"    [{name}] ok")
    finally:
        print(f"    [{name}] cleanup runs either way")


def main() -> None:
    header(
        "Lesson 3 - Exceptions and context managers",
        "Python raises early and often. Catch precisely.",
    )

    step("try / except / else / finally: what runs when")
    for text in ('{"a": 1}', "{bad"):
        try:
            data = json.loads(text)
        except json.JSONDecodeError:
            print(f"  {text!r:<10} except: could not parse")
        else:  # only when NO exception happened: keeps the try block tiny
            print(f"  {text!r:<10} else  : parsed {data}")
        finally:
            print(f"  {text!r:<10} finally: always runs")

    step("Catch the most specific type first; never a bare `except:`")
    for action in (lambda: {}["missing"], lambda: int("x"), lambda: [][0]):
        try:
            action()
        except KeyError as exc:
            print("  KeyError :", exc)
        except (ValueError, IndexError) as exc:  # several types, one handler
            print(f"  {type(exc).__name__:<8} :", exc)
    note(
        "`except Exception` hides your own bugs. Catch what you can handle, let the rest crash loudly."
    )

    step("Your own hierarchy + `raise ... from`: translate low-level errors")
    try:
        load_config("{oops")
    except ConfigError as exc:
        print("  caught    :", repr(exc))
        print("  __cause__ :", repr(exc.__cause__))
        print(
            "  is an AppError:",
            isinstance(exc, AppError),
            "  is a ValueError:",
            isinstance(exc, ValueError),
        )
    note(
        "`raise X from e` is explicit chaining. A plain `raise X` inside except shows 'during handling...'."
    )

    step("Add context without changing the type: exception notes (3.11+)")
    try:
        try:
            int("12x")
        except ValueError as exc:
            exc.add_note("while reading column 'seats' of customers.csv, row 14")
            raise
    except ValueError as exc:
        print("  message:", exc, "\n  notes  :", exc.__notes__)

    step("Context managers: cleanup that cannot be forgotten")
    with stage("load"):
        print("    doing work")
    with suppress(FileNotFoundError):  # 'ignore exactly this error' in one line
        open("/definitely/not/here.txt", encoding="utf-8")  # noqa: SIM115
    try:
        with stage("parse"):
            raise ValueError("boom")
    except ValueError:
        print("  the ValueError still reached the caller")
    note(
        "TS analogy: try { ... } finally { ... }, but reusable. `async with` is the async version (module 04)."
    )


if __name__ == "__main__":
    run(main)
