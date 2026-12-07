"""Lesson helpers: pick offline vs live automatically, and print output that reads like a tutor.

Every ``lesson_*.py`` script follows the same recipe::

    from academy.runner import lesson_client, header, step, show, run
    from academy.fakes import text_message

    CANNED = [text_message("Paris.")]          # what the model "says" in OFFLINE mode

    def main() -> None:
        header("Hello, Claude", "Your first API call.")
        client = lesson_client(CANNED)         # real client if credentials exist, else a fake
        ...

    if __name__ == "__main__":
        run(main)

Offline mode replays HAND-WRITTEN example responses. They show the *shape* of real responses
(content blocks, stop reasons, usage) but they are not real model output -- the banner says so.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from typing import Any

from rich.console import Console
from rich.panel import Panel
from rich.pretty import Pretty

from academy import config
from academy.fakes import FakeAnthropic, Scripted
from academy.llm import NO_CREDENTIALS_HELP, friendly_api_errors, get_client, has_credentials

console = Console(highlight=False)


def is_live() -> bool:
    """Should lessons call the real API right now?"""
    if config.MODE == "offline":
        return False
    if config.MODE == "live":
        return True
    return has_credentials()


def lesson_client(canned: Sequence[Scripted] = ()) -> Any:
    """Return the real SDK client (live) or a FakeAnthropic replaying ``canned`` (offline)."""
    if is_live():
        console.print(
            Panel.fit(
                f"[bold green]LIVE MODE[/] -- calling the real API with [bold]{config.MODEL}[/]",
                border_style="green",
            )
        )
        return get_client()
    console.print(
        Panel.fit(
            "[bold yellow]OFFLINE MODE[/] -- no API credentials found, so this lesson replays "
            "[bold]hand-written example responses[/].\nThey show the real response SHAPE, but they "
            "are not real model output.\nFor live answers see docs/api-access.md.",
            border_style="yellow",
        )
    )
    return FakeAnthropic(canned)


def header(title: str, blurb: str = "") -> None:
    console.rule(f"[bold]{title}[/]")
    if blurb:
        console.print(blurb)
        console.print()


def step(text: str) -> None:
    """Announce what the next chunk of the lesson is about to show."""
    console.print(f"\n[bold cyan]> {text}[/]")


def note(text: str) -> None:
    """A tutor aside."""
    console.print(f"[dim]  tutor: {text}[/]")


def show(label: str, value: Any) -> None:
    """Pretty-print a value under a label (dicts/lists/pydantic objects/SDK messages)."""
    if hasattr(value, "model_dump"):
        value = value.model_dump(exclude_none=True)
    console.print(f"[bold]{label}[/]")
    console.print(Pretty(value, indent_size=2, expand_all=True), soft_wrap=True)


def show_json(label: str, value: Any) -> None:
    console.print(f"[bold]{label}[/]")
    console.print_json(json.dumps(value, default=str))


def run(main: Callable[[], None]) -> None:
    """Run a lesson's ``main`` with friendly handling of the usual first-day API errors."""
    with friendly_api_errors():
        main()


__all__ = [
    "NO_CREDENTIALS_HELP",
    "console",
    "header",
    "is_live",
    "lesson_client",
    "note",
    "run",
    "show",
    "show_json",
    "step",
]
