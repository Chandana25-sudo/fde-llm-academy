"""Lesson 6 -- a command-line tool with Typer, tested without a terminal.

    uv run python modules/03_files_errors_cli/lesson_06_typer_cli.py

Typer builds a CLI from a function's type hints (like commander/yargs, but with no schema to
write twice). Here we define the app AND drive it with CliRunner, exactly as the tests do.
To use it for real you would end the file with `if __name__ == "__main__": app()`.
"""

import json
import re
import tempfile
from collections import Counter
from pathlib import Path
from typing import Annotated

import typer
from typer.testing import CliRunner

from academy.runner import header, note, run, step

app = typer.Typer(help="Acme text tools.", add_completion=False, no_args_is_help=True)


@app.command()
def words(
    path: Annotated[Path, typer.Argument(help="A UTF-8 text file")],
    top: Annotated[int, typer.Option(min=1, help="How many words to show")] = 3,
    as_json: Annotated[bool, typer.Option("--json", help="Print JSON instead of text")] = False,
) -> None:
    """Show the most common words in a file."""
    if not path.is_file():
        typer.echo(f"error: file not found: {path}", err=True)  # errors go to STDERR
        raise typer.Exit(code=1)  # non-zero exit code = failure, for scripts and CI
    counts = Counter(re.findall(r"[a-z0-9']+", path.read_text(encoding="utf-8").lower()))
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))[:top]
    if as_json:
        typer.echo(json.dumps(dict(ranked)))
    else:
        for word, count in ranked:
            typer.echo(f"{word}: {count}")


@app.command()
def version() -> None:
    """Print the version."""
    typer.echo("acme-tools 1.0.0")


def first_message(stderr: str) -> str:
    """Typer draws usage errors in a box; return the line inside it, or the first plain line."""
    for line in stderr.splitlines():
        if "\u2502" in line:
            return line.strip("\u2502 ").strip()
    return stderr.strip().splitlines()[0]


def show(runner: CliRunner, args: list[str], scrub: str) -> None:
    result = runner.invoke(app, args)
    clean = lambda text: text.replace(scrub, "<tmp>")  # noqa: E731  (keeps the output stable)
    print(f"  $ acme {clean(' '.join(args))}")
    print(f"    exit code: {result.exit_code}")
    print(f"    stdout   : {clean(result.stdout.strip())!r}")
    if result.stderr.strip():
        print(f"    stderr   : {clean(first_message(result.stderr))!r}")


def main() -> None:
    header("Lesson 6 - A Typer CLI", "Arguments, options, exit codes, stdout vs stderr, and tests.")
    runner = CliRunner()

    with tempfile.TemporaryDirectory() as tmp:
        sample = Path(tmp) / "notes.txt"
        sample.write_text("The cat sat. The dog sat. The END.", encoding="utf-8")

        step("The happy path: a positional ARGUMENT and an --option with a default")
        show(runner, ["words", str(sample)], tmp)
        show(runner, ["words", str(sample), "--top", "1"], tmp)
        show(runner, ["words", str(sample), "--json", "--top", "2"], tmp)

        step("Failures: YOUR errors exit 1 with a message on stderr; USAGE errors exit 2")
        show(runner, ["words", str(Path(tmp) / "missing.txt")], tmp)
        show(runner, ["words", str(sample), "--top", "0"], tmp)
        show(runner, ["words"], tmp)
        note(
            "Convention: 0 = success, 1 = the tool failed, 2 = you called it wrongly. Scripts rely on this."
        )

        step("Free help text, generated from the docstrings and hints")
        show(runner, ["version"], tmp)
        help_lines = runner.invoke(app, ["--help"]).stdout.splitlines()
        wanted = ("Usage", "Acme text tools", "words", "version")
        print(
            "\n".join(
                "    " + line.rstrip().replace("root", "acme")
                for line in help_lines
                if any(w in line for w in wanted)
            )
        )

    note(
        "A Typer app with ONE command has no subcommand name. Keep two commands (or use a callback)."
    )


if __name__ == "__main__":
    run(main)
