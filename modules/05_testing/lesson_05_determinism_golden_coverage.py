"""Lesson 5 -- determinism, golden files and coverage.

    uv run python modules/05_testing/lesson_05_determinism_golden_coverage.py

Three habits that separate a test suite you trust from one you re-run "just in case":
make results repeatable, snapshot big outputs, and measure what your tests never touch.
"""

import difflib
import os
import random
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from academy.runner import console, header, note, run, step

SHIPPING = """
def shipping_cents(weight_kg, country):
    if weight_kg <= 0:
        raise ValueError("weight must be positive")
    base = 500 if weight_kg <= 2 else 500 + 150 * (weight_kg - 2)
    if country != "US":
        base *= 2
    return base
"""

TEST_SHIPPING = """
from shipping import shipping_cents


def test_light_domestic_parcel():
    assert shipping_cents(1, "US") == 500


def test_heavy_domestic_parcel():
    assert shipping_cents(4, "US") == 800
"""


def check_golden(actual: str, path: Path, *, update: bool = False) -> None:
    """A snapshot test by hand (this is exercise 8 of this module)."""
    if update:
        path.write_text(actual)
        return
    expected = path.read_text()
    if expected != actual:
        diff = difflib.unified_diff(
            expected.splitlines(), actual.splitlines(), "golden", "actual", lineterm=""
        )
        raise AssertionError("\n".join(diff))


def render_report(rows: list[tuple[str, int]]) -> str:
    return "".join(f"{name:<8}{cents / 100:>8.2f}\n" for name, cents in sorted(rows))


def main() -> None:
    header("Lesson 5 - Determinism, golden files, coverage")

    step("1. Determinism: the same input must give the same output, every run")
    unseeded = [random.random() for _ in range(3)], [random.random() for _ in range(3)]
    print("two unseeded runs equal?   ", unseeded[0] == unseeded[1], " <- a flaky test in waiting")
    seeded = (
        [random.Random(7).random() for _ in range(3)],
        [random.Random(7).random() for _ in range(3)],
    )
    print("two seeded runs equal?     ", seeded[0] == seeded[1], " <- inject the RNG, or a seed")
    print("set order is not a contract:", sorted({"b", "a", "c"}), "<- sort before you compare")
    note(
        "Sources of flakiness: time, randomness, set/dict-order assumptions, the network, shared files."
    )
    note("LLM output is the biggest one. That is why unit tests use FakeAnthropic, not the model.")

    step("2. Golden files: snapshot a big output once, then review diffs")
    rows = [("pen", 150), ("ink", 999), ("cap", 75)]
    with tempfile.TemporaryDirectory() as tmp:
        golden = Path(tmp) / "report.golden.txt"
        check_golden(render_report(rows), golden, update=True)
        print("golden written:\n" + golden.read_text())
        check_golden(render_report(rows), golden)
        print("unchanged output -> matches")
        try:
            check_golden(render_report([("pen", 175), *rows[1:]]), golden)
        except AssertionError as exc:
            print("changed output -> the failure IS the diff:\n" + str(exc))
    note("Review the diff when you update a golden. Rubber-stamping `--update` defeats the point.")

    step("3. Coverage: which lines did the tests never run?")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        (root / "shipping.py").write_text(SHIPPING.lstrip("\n"))
        (root / "test_shipping.py").write_text(TEST_SHIPPING.lstrip("\n"))
        args = ["-q", "--cov=shipping", "--cov-report=term-missing", "-p", "no:cacheprovider"]
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_ADDOPTS": ""}
        out = subprocess.run(
            [sys.executable, "-m", "pytest", *args],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            timeout=60,
        )
        console.print(f"[bold green]$ pytest {shlex.join(args)}[/]")
        print(
            "\n".join(ln for ln in out.stdout.splitlines() if ln.strip()).replace(
                str(root), "<tmp>"
            )
        )
    note(
        "`Missing` lists line numbers no test executed: here the ValueError and the non-US branch."
    )
    note("100% coverage means every line RAN, not that anything was CHECKED. Use it to find holes.")


if __name__ == "__main__":
    run(main)
