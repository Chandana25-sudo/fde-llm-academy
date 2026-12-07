"""`academy` -- your tutor in the terminal.

    uv run academy doctor          check your setup and tell me what to do next
    uv run academy list            the course map
    uv run academy progress        run every module's exercises and show a scoreboard
    uv run academy test 7          run the exercises for module 7 (or: `test rag`)
    uv run academy roleplay        practise a customer discovery call (needs API access)

TS analogy: think of this as the little `package.json` "scripts" menu for the whole course.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import os
import re
import shutil
import subprocess
import sys

import typer
from rich.console import Console
from rich.table import Table

from academy import config
from academy.catalog import ENGAGEMENTS, MODULES, Module, find_module
from academy.llm import describe_mode, friendly_api_errors, get_client, has_credentials, text_of

app = typer.Typer(
    help="FDE LLM Academy -- your tutor in the terminal.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console(highlight=False)

OK, WARN, BAD = "[green]ok[/]", "[yellow]!![/]", "[red]xx[/]"


# --------------------------------------------------------------------------- doctor ----
@app.command()
def doctor(
    live: bool = typer.Option(
        False, "--live", help="Also make ONE tiny real API call to prove your credentials work."
    ),
) -> None:
    """Check your setup and tell you what to do next."""
    table = Table(title="academy doctor", show_lines=False)
    table.add_column("", width=3)
    table.add_column("check")
    table.add_column("detail")

    def add(status: str, check: str, detail: str) -> None:
        table.add_row(status, check, detail)

    py = sys.version_info
    add(OK if py >= (3, 11) else BAD, "Python >= 3.11", f"{py.major}.{py.minor}.{py.micro}")

    for pkg in ("anthropic", "pydantic", "httpx", "fastapi", "mcp", "typer", "pytest"):
        try:
            add(OK, f"package: {pkg}", importlib.metadata.version(pkg))
        except importlib.metadata.PackageNotFoundError:
            add(BAD, f"package: {pkg}", "missing -- run `uv sync`")

    add(
        OK if shutil.which("uv") else WARN,
        "uv on PATH",
        "found"
        if shutil.which("uv")
        else "not found (only needed to install/sync; see docs/setup-new-laptop.md)",
    )
    add(
        OK if shutil.which("git") else WARN,
        "git on PATH",
        "found" if shutil.which("git") else "not found",
    )
    add(
        OK if shutil.which("docker") else WARN,
        "docker on PATH",
        "found" if shutil.which("docker") else "not found (only module 14 needs it; optional)",
    )

    add(
        OK if (config.REPO_ROOT / ".env").exists() else WARN,
        ".env file",
        "present" if (config.REPO_ROOT / ".env").exists() else "none (optional; copy .env.example)",
    )

    creds = has_credentials()
    add(
        OK if creds else WARN,
        "API credentials",
        "found (value not shown)" if creds else "none found -> lessons run OFFLINE (that's fine)",
    )
    if os.environ.get("ANTHROPIC_BASE_URL"):
        add(OK, "ANTHROPIC_BASE_URL", "set (custom gateway; value not shown)")
    add(OK, "lesson mode", describe_mode())
    add(OK, "model", config.MODEL)
    console.print(table)

    if live:
        console.print("\n[bold]Live check[/] -- one small request, a fraction of a cent:")
        with friendly_api_errors():
            client = get_client()
            reply = client.messages.create(
                model=config.MODEL,
                max_tokens=1024,
                output_config={"effort": "low"},
                messages=[{"role": "user", "content": "Reply with exactly one word: ready"}],
            )
            console.print(f"  stop_reason={reply.stop_reason!r}  text={text_of(reply)!r}")
            console.print(
                f"  tokens in/out = {reply.usage.input_tokens}/{reply.usage.output_tokens}"
            )
            console.print("[green]Live API works.[/]")

    console.print(
        "\n[bold]Next:[/] open [cyan]modules/00_setup/README.md[/], then follow ROADMAP.md. "
        "Run `uv run academy list` for the course map."
    )


# ----------------------------------------------------------------------------- list ----
@app.command("list")
def list_modules() -> None:
    """Show the course map."""
    table = Table(title="FDE LLM Academy -- course map")
    table.add_column("#", justify="right")
    table.add_column("module")
    table.add_column("hrs", justify="right")
    table.add_column("phase")
    table.add_column("you will learn")
    for m in MODULES:
        table.add_row(m.label, m.title, f"{m.hours:g}", m.track, m.summary)
    console.print(table)

    eng = Table(title="Engagements (capstones -- play the FDE)")
    eng.add_column("#", justify="right")
    eng.add_column("engagement")
    eng.add_column("hrs", justify="right")
    eng.add_column("what it practises")
    for e in ENGAGEMENTS:
        eng.add_row(str(e.number), e.title, f"{e.hours:g}", e.summary)
    console.print(eng)
    console.print(
        "\nThe non-code half of the job lives in [cyan]fde/[/] -- start with fde/README.md."
    )


# ------------------------------------------------------------------------- progress ----
_COUNT = re.compile(r"(\d+) (passed|failed|error|errors|skipped)")


def run_pytest_counts(target: str) -> dict[str, int]:
    """Run pytest on a path and return {"passed": n, "failed": n, ...}."""
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            target,
            "-q",
            "--no-header",
            "--tb=no",
            "-p",
            "no:cacheprovider",
        ],
        capture_output=True,
        text=True,
        cwd=config.REPO_ROOT,
        check=False,
    )
    counts: dict[str, int] = {"passed": 0, "failed": 0, "error": 0, "skipped": 0}
    tail = proc.stdout.strip().splitlines()[-1] if proc.stdout.strip() else ""
    for number, word in _COUNT.findall(tail):
        counts["error" if word.startswith("error") else word] += int(number)
    return counts


@app.command()
def progress() -> None:
    """Run each module's exercises and show a scoreboard."""
    table = Table(title="Your progress (exercise tests)")
    table.add_column("#", justify="right")
    table.add_column("module")
    table.add_column("passing", justify="right")
    table.add_column("status")
    total_pass = total_all = 0
    for m in MODULES:
        if not (m.path / "test_exercises.py").exists():
            table.add_row(m.label, m.title, "-", "[dim]reading only[/]")
            continue
        c = run_pytest_counts(str(m.path.relative_to(config.REPO_ROOT)))
        total = c["passed"] + c["failed"] + c["error"]
        total_pass += c["passed"]
        total_all += total
        if total and c["passed"] == total:
            status = "[green]done[/]"
        elif c["passed"]:
            status = "[yellow]in progress[/]"
        else:
            status = "[dim]not started[/]"
        table.add_row(m.label, m.title, f"{c['passed']}/{total}", status)
    console.print(table)
    if total_all:
        console.print(f"\nOverall: [bold]{total_pass}/{total_all}[/] exercise tests passing.")


# ---------------------------------------------------------------------------- test ----
@app.command()
def test(
    module: str = typer.Argument(..., help="Module number or part of its name, e.g. 7 or rag"),
) -> None:
    """Run one module's exercise tests with friendly output."""
    m: Module | None = find_module(module)
    if m is None:
        console.print(f"[red]No module matches {module!r}.[/] Try `academy list`.")
        raise typer.Exit(1)
    rel = str(m.path.relative_to(config.REPO_ROOT))
    console.print(f"Running [bold]{m.title}[/] ({rel}) -- fix the first failure, then re-run.\n")
    code = subprocess.call(
        [sys.executable, "-m", "pytest", rel, "-x", "-q", "--tb=short", "-p", "no:cacheprovider"],
        cwd=config.REPO_ROOT,
    )
    raise typer.Exit(code)


# ------------------------------------------------------------------------- roleplay ----
@app.command()
def roleplay(
    persona: str = typer.Argument(
        "acme-support", help="Which customer to talk to (see fde/simulations)."
    ),
) -> None:
    """Practise a discovery call: an LLM plays the customer, you ask the questions."""
    try:
        roleplay_module = importlib.import_module("academy.roleplay")
    except ModuleNotFoundError:
        console.print("[yellow]The roleplay simulator isn't installed in this checkout.[/]")
        raise typer.Exit(1) from None
    roleplay_module.run_roleplay(persona)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
