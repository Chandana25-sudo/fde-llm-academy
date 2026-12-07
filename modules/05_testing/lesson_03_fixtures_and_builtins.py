"""Lesson 3 -- fixtures, the built-in helpers, marks and an async test.

    uv run python modules/05_testing/lesson_03_fixtures_and_builtins.py

A fixture is "beforeEach/afterEach as a function argument": name it in a test's parameters and
pytest builds it, passes it in, and cleans it up. `--setup-show` makes that visible.
"""

import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

from rich.syntax import Syntax

from academy.runner import console, header, note, run, step

FIXTURES = """
import logging
import os

import pytest


@pytest.fixture(scope="module")
def catalog():  # built ONCE for this file
    return {"pen": 150, "ink": 999}


@pytest.fixture
def cart(catalog):  # built fresh for EVERY test; may use other fixtures
    items = []
    yield items  # the test runs here
    items.clear()  # teardown, even if the test failed (like afterEach / finally)


def test_add(cart, catalog):
    cart.append(catalog["pen"])
    assert cart == [150]


def test_fresh_every_time(cart):
    assert cart == []


def test_tmp_path(tmp_path):  # a private temp folder, deleted later
    (tmp_path / "out.txt").write_text("hi")
    assert (tmp_path / "out.txt").read_text() == "hi"


def test_monkeypatch(monkeypatch):  # change env/attributes; undone automatically
    monkeypatch.setenv("REGION", "eu")
    assert os.environ["REGION"] == "eu"


def test_capsys(capsys):  # capture what the code printed
    print("hello")
    assert capsys.readouterr().out == "hello\\n"


def test_caplog(caplog):  # capture log records
    logging.getLogger("triage").warning("slow response")
    assert "slow response" in caplog.text
"""

MARKS = """
import httpx
import pytest


@pytest.mark.skip(reason="demo: skipped on purpose")
def test_skipped():
    raise AssertionError("never runs")


@pytest.mark.xfail(reason="known bug #123", strict=True)
def test_known_bug():
    assert 1 + 1 == 3


@pytest.mark.slow
def test_slow_thing():
    assert True


async def test_async_http():  # plain `async def`: asyncio_mode = auto in pytest.ini
    transport = httpx.MockTransport(lambda request: httpx.Response(200, json={"ok": True}))
    async with httpx.AsyncClient(transport=transport, base_url="https://x.example.test") as c:
        assert (await c.get("/ping")).json() == {"ok": True}
"""

INI = "[pytest]\nasyncio_mode = auto\nmarkers =\n    slow: takes more than a second\n"


def demo(files: dict[str, str], *args: str, show: bool = True) -> None:
    """Write ``files`` to a temp folder, show them, run pytest there and print what it says."""
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        for name, source in files.items():
            (root / name).write_text(source.lstrip("\n"))
            if show:
                console.print(f"[bold]{name}[/]")
                lang = "python" if name.endswith(".py") else "ini"
                console.print(Syntax(source.strip("\n"), lang, theme="ansi_dark", word_wrap=True))
        cmd = [sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "--color=no", *args]
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTEST_ADDOPTS": ""}
        out = subprocess.run(cmd, cwd=root, env=env, capture_output=True, text=True, timeout=60)
        console.print(f"\n[bold green]$ pytest {shlex.join(args)}[/]")
        noise = ("platform ", "plugins:", "asyncio:", "configfile:")
        kept = [ln for ln in out.stdout.splitlines() if not ln.startswith(noise)]
        print("\n".join(kept).replace(str(root), "<tmp>"))


def main() -> None:
    header("Lesson 3 - Fixtures and the built-ins", "Setup and teardown by argument name.")

    step("--setup-show prints when each fixture is built (SETUP) and cleaned up (TEARDOWN)")
    demo({"test_fixtures.py": FIXTURES}, "--setup-show", "-q", "-k", "add or fresh")
    note("`M catalog` = module scope: built once. `F cart` = function scope: rebuilt per test.")
    note("Code after `yield` is teardown. It runs even when the test fails -- like try/finally.")
    note("`event_loop_policy` comes from the pytest-asyncio plugin. Ignore it.")

    step("The built-ins: tmp_path, monkeypatch, capsys, caplog -- all undone after each test")
    demo({"test_fixtures.py": FIXTURES}, "-v", show=False)
    note("Each test above used one built-in; pytest undid the env var and deleted the temp folder.")

    step("Marks: skip, xfail, a custom `slow` mark -- and an async test with a mocked HTTP client")
    files = {"pytest.ini": INI, "test_marks.py": MARKS}
    demo(files, "-v", "-rsx")
    demo(files, "-v", "-m", "not slow", show=False)
    note(
        "`xfail(strict=True)` goes red if the 'known bug' ever starts passing: a reminder to remove it."
    )
    note("`-m 'not slow'` is how you keep the inner loop fast. Register marks in pytest.ini.")
    note(
        "In THIS repo the same idea is built in: `@pytest.mark.live` is skipped without --run-live."
    )


if __name__ == "__main__":
    run(main)
