"""Pytest wiring for the whole course.

Two things happen here, and you never have to think about either while learning:

1. The ``ex`` fixture loads the module-under-test for each lesson folder:
      - normally  -> ``exercises.py``  (YOUR code; tests fail until you implement it)
      - with ``ACADEMY_SOLUTIONS=1`` -> ``solutions.py`` (the reference answers)
   Peeking at solutions is allowed -- but try first. ``make solutions`` runs them all.

2. Tests marked ``@pytest.mark.live`` call the real Claude API. They are skipped unless you pass
   ``--run-live`` (so the suite is always free, fast and deterministic).
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from types import ModuleType

import pytest


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--run-live", action="store_true", default=False, help="run tests that call the real API"
    )


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if config.getoption("--run-live"):
        return
    skip_live = pytest.mark.skip(reason="needs the real API; run with --run-live")
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip_live)


def using_solutions() -> bool:
    return os.environ.get("ACADEMY_SOLUTIONS") == "1"


def load_exercise_module(folder: Path) -> ModuleType:
    """Import ``exercises.py`` (or ``solutions.py``) from a lesson folder under a unique name."""
    filename = "solutions.py" if using_solutions() else "exercises.py"
    path = folder / filename
    if not path.exists():
        raise FileNotFoundError(f"{path} does not exist")
    name = f"academy_{folder.name}_{path.stem}"
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    # dataclasses / pydantic look themselves up in sys.modules, so register before executing.
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def ex(request: pytest.FixtureRequest) -> ModuleType:
    """The module whose functions the tests in this folder exercise."""
    return load_exercise_module(Path(request.path).parent)
