"""Lesson 1 -- your first pytest tests, run for real.

    uv run python modules/05_testing/lesson_01_first_tests.py

The lesson writes a tiny project (cart.py + test_cart.py) into a throwaway folder, shows you the
code, and runs the REAL pytest on it. Read each file, then read what pytest says about it.
Nothing touches the network and nothing is left on disk afterwards.
"""

import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from rich.syntax import Syntax

from academy.runner import console, header, note, run, step

CART = '''
def total_cents(items):
    """items: a list of (name, price_in_cents, quantity)."""
    return sum(price * qty for _, price, qty in items)


def apply_discount(cents, percent):
    if not 0 <= percent <= 100:
        raise ValueError("percent must be between 0 and 100")
    return round(cents * (100 - percent) / 100)
'''

TEST_CART = """
import pytest

from cart import apply_discount, total_cents


def test_total_of_nothing_is_zero():
    assert total_cents([]) == 0


def test_total_multiplies_price_by_quantity():
    assert total_cents([("pen", 150, 2), ("ink", 999, 1)]) == 1299


@pytest.mark.parametrize("percent, expected", [(0, 1000), (10, 900), (100, 0)])
def test_discount(percent, expected):
    assert apply_discount(1000, percent) == expected


def test_discount_rejects_nonsense():
    with pytest.raises(ValueError, match="between 0 and 100"):
        apply_discount(1000, 101)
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
    header("Lesson 1 - Your first tests", "A test is just a function. `assert` is the whole API.")
    files = {"cart.py": CART, "test_cart.py": TEST_CART}

    step("Run the tests verbosely: every test gets a line, parametrize makes one per case")
    demo(files, "-v")
    note("pytest finds test_*.py files and test_* functions by NAME. No describe/it, no imports.")
    note("`assert a == b` is plain Python; on failure pytest rewrites it to show both sides.")

    step("Select tests by name with -k (like `jest -t`), and list them without running")
    demo(files, "-k", "discount", "--collect-only", "-q", show=False)
    note("Each parametrize case is its own test with an id like test_discount[10-900].")
    note("Run one exactly: `pytest 'test_cart.py::test_discount[10-900]'`.")


if __name__ == "__main__":
    run(main)
