"""Lesson 2 -- how to READ a pytest failure.

    uv run python modules/05_testing/lesson_02_reading_a_failure.py

Four tests fail on purpose, each in a different way. A failing test is not bad news: it is a
report. Learn its layout once and you will find most bugs in under a minute.
"""

import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from rich.syntax import Syntax

from academy.runner import console, header, note, run, step

INVENTORY = """
def reorder_quantity(stock, sku):
    return max(0, 20 - stock[sku])


def average_price(prices):
    return sum(prices) / len(prices)
"""

TEST_INVENTORY = """
import pytest

from inventory import average_price, reorder_quantity

STOCK = {"pen": 5, "ink": 30}


def test_wrong_expectation():
    assert reorder_quantity(STOCK, "pen") == 20


def test_bug_inside_our_code():
    assert reorder_quantity(STOCK, "cap") == 20


def test_expected_error_has_a_different_type():
    with pytest.raises(ValueError):
        average_price([])


def test_dict_difference():
    actual = {"sku": "pen", "qty": 5, "tags": ["office", "cheap"]}
    assert actual == {"sku": "pen", "qty": 15, "tags": ["office"]}
"""


def demo(files: dict[str, str], *args: str, show: bool = True) -> None:
    """Write ``files`` to a temp folder, show them, run pytest there and print what it says."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        for name, source in files.items():
            (root / name).write_text(source.lstrip("\n"))
            if show and name.endswith(".py"):
                console.print(f"[bold]{name}[/]")
                code = Syntax(
                    source.strip("\n"),
                    "python",
                    line_numbers=True,
                    theme="ansi_dark",
                    word_wrap=True,
                )
                console.print(code)
        cmd = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--color=no", *args]
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_ADDOPTS": ""}
        out = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, timeout=60)
        console.print(f"\n[bold green]$ pytest {shlex.join(args)}[/]")
        noise = ("platform ", "plugins:", "asyncio:")
        kept = [ln for ln in out.stdout.splitlines() if not ln.startswith(noise)]
        print("\n".join(kept).replace(str(root), "<tmp>"))


def main() -> None:
    header("Lesson 2 - Reading a failure", "Four different ways a test can fail. Spot the pattern.")
    files = {"inventory.py": INVENTORY, "test_inventory.py": TEST_INVENTORY}

    step("One failure, in pytest's default (long) style. Read it top to bottom")
    demo(files, "-q", "-k", "bug_inside")
    note("Banner `___ test_name ___` = which test failed. Everything below belongs to it.")
    note("`>` marks the exact line that raised. The lines around it are the test's source.")
    note(
        "The report then FOLLOWS the call into inventory.py and prints its arguments (stock, sku)."
    )
    note("`E` lines say WHY: here KeyError: 'cap'. Last line of the report = the real cause.")

    step("All of them, compactly (--tb=short). Which failures are bugs, which are bad tests?")
    demo(files, "-q", "--tb=short", "-k", "not dict", show=False)
    note(
        "Test 1: traceback ends in the TEST file, values shown: `assert 15 == 20`. Expectation wrong."
    )
    note("Test 2: ends in inventory.py: a real bug (unknown SKU crashes) -> fix the code.")
    note(
        "Test 3: you promised ValueError but got ZeroDivisionError. pytest.raises lets a different"
    )
    note("  type escape. Decide which is right, then fix the code or the test -- not both blindly.")

    step("Comparing big structures: -vv prints exactly which keys differ")
    demo(files, "-vv", "--tb=short", "-k", "dict", show=False)
    note("Read the Differing items. No print() debugging needed.")

    step("Triage a big red run: one line per failure, or stop at the first one")
    demo(files, "-q", "--tb=line", "-k", "not dict", show=False)
    demo(files, "-q", "-x", "--tb=no", show=False)
    note("-x stops at the first failure; in a normal run `--lf` re-runs only the last failures.")
    note("Order of attack: LAST traceback line, then the `>` line, then the E lines.")


if __name__ == "__main__":
    run(main)
