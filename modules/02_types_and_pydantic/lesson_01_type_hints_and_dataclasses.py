"""Lesson 1 -- type hints are NOT enforced at runtime; dataclasses write the boilerplate.

uv run python modules/02_types_and_pydantic/lesson_01_type_hints_and_dataclasses.py
"""

from __future__ import annotations

import typing
from dataclasses import FrozenInstanceError, asdict, dataclass, field, replace

from academy.runner import header, note, run, step


def double(x: int) -> int:
    return x * 2


def total(
    prices: list[float], tax: float | None = None, *, labels: dict[str, str] | None = None
) -> float:
    """Modern hints (3.10+): list of float, `X | None` instead of Optional, built-in generics."""
    return sum(prices) * (1 + (tax or 0))


@dataclass
class LineItem:
    sku: str
    quantity: int = 1
    tags: list[str] = field(
        default_factory=list
    )  # a NEW list per instance (the mutable-default fix)

    def __post_init__(self) -> None:  # runs right after the generated __init__
        if self.quantity < 1:
            raise ValueError(f"quantity must be >= 1, got {self.quantity}")


@dataclass(frozen=True, order=True)
class Version:
    major: int
    minor: int = 0


def main() -> None:
    header(
        "Lesson 1 - Type hints and dataclasses",
        "Hints are for you and your tools. Dataclasses are for structure.",
    )

    step("Hints are NOT checked when the program runs")
    print("  double(21)   ->", double(21))
    # The ignore comment is on purpose: pyright DOES flag this call, and the lesson shows it still runs.
    wrong = double("ab")  # pyright: ignore[reportArgumentType]
    print("  double('ab') ->", wrong, "  <- a str sneaks through; Python does not complain")
    note(
        "pyright or mypy would flag that call BEFORE you run it. Run `uv run pyright` in this repo."
    )

    step("Modern syntax: built-in generics, `X | None`, keyword-only after *")
    print("  total([1.0, 2.5], tax=0.2) ->", total([1.0, 2.5], tax=0.2))
    print("  hints are data:", typing.get_type_hints(total))
    note("Old tutorials use List and Optional from typing. On 3.11+ write list, dict and X | None.")

    step("A dataclass generates __init__, __repr__ and __eq__")
    a, b = LineItem("A-1", quantity=2), LineItem("A-1", quantity=2)
    print("  repr :", a)
    print("  a == b:", a == b, "  a is b:", a is b, "  asdict:", asdict(a))
    print("  replace:", replace(a, quantity=5), "  (an updated COPY, like {...a, quantity: 5})")

    step("default_factory: the safe way to give every instance its own list")
    first, second = LineItem("X"), LineItem("Y")
    first.tags.append("fragile")
    print("  first.tags:", first.tags, "  second.tags:", second.tags)
    try:

        @dataclass
        class Broken:
            tags: list[str] = []  # noqa: RUF008  (the trap, on purpose)

    except ValueError as exc:
        print("  dataclass refuses a bare list default:", exc)

    step("frozen=True gives immutability; order=True gives <, > and sorting")
    versions = sorted([Version(2, 1), Version(1, 9), Version(2)])
    print("  sorted:", versions)
    try:
        versions[0].major = 99  # type: ignore[misc]
    except FrozenInstanceError as exc:
        print("  frozen:", type(exc).__name__)

    step("__post_init__ lets you write a check by hand...")
    try:
        LineItem("A-1", quantity=0)
    except ValueError as exc:
        print("  LineItem('A-1', quantity=0) ->", exc)

    step("...but a dataclass does NOT check types or convert anything")
    junk = Version(major="two", minor=None)  # type: ignore[arg-type]
    print("  accepted without complaint:", junk)
    note(
        "Hand-written checks cover only what you remembered to write. Lesson 3 hands that job to Pydantic."
    )


if __name__ == "__main__":
    run(main)
