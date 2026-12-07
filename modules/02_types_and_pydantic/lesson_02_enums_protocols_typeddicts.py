"""Lesson 2 -- Enum, Literal, Protocol, TypedDict, NamedTuple: the shapes of data and behaviour.

uv run python modules/02_types_and_pydantic/lesson_02_enums_protocols_typeddicts.py
"""

from __future__ import annotations

import typing
from enum import StrEnum, auto
from typing import Literal, NamedTuple, NotRequired, Protocol, TypedDict, runtime_checkable

from academy.runner import header, note, run, step


class Priority(StrEnum):
    """StrEnum (3.11+): members ARE strings, so they compare and JSON-encode as text."""

    LOW = "low"
    HIGH = "high"
    URGENT = auto()  # auto() in a StrEnum is the lowercase member name: "urgent"


@runtime_checkable
class Closeable(Protocol):
    """Structural typing: ANY object with a close() method qualifies. No `implements` needed."""

    def close(self) -> None: ...


class Connection:
    def close(self) -> None:
        print("    connection closed")


class UserRecord(TypedDict):
    name: str
    age: NotRequired[int]  # may be absent, like `age?: number`


class Point(NamedTuple):
    x: float
    y: float = 0.0


def shutdown(resource: Closeable) -> None:
    resource.close()


def main() -> None:
    header(
        "Lesson 2 - Enums, Protocols and TypedDicts",
        "TypeScript's union types and interfaces, in Python.",
    )

    step("StrEnum = a TS string-literal union that you can also iterate and validate")
    print("  members      :", list(Priority))
    print("  Priority('high') ->", repr(Priority("high")), "  == 'high':", Priority.HIGH == "high")
    print(
        "  .name / .value:",
        Priority.URGENT.name,
        Priority.URGENT.value,
        "  f-string:",
        f"{Priority.LOW}",
    )
    try:
        Priority("critical")
    except ValueError as exc:
        print("  Priority('critical') ->", exc)
    note("Use an Enum whenever a field has a closed set of values. The error lists the legal ones.")

    step("Literal: the exact TS string-literal type, checked by the type checker")
    Direction = Literal["asc", "desc"]
    print("  allowed values:", typing.get_args(Direction))
    note("Literal is not enforced at runtime by itself. Pydantic (lesson 3) does enforce it.")

    step("Protocol = a TS interface, matched by SHAPE not by declaration")
    print("  Connection has close():", isinstance(Connection(), Closeable))
    print("  a plain object      :", isinstance(object(), Closeable))
    shutdown(Connection())
    note(
        "@runtime_checkable lets isinstance() check for the METHODS. Without it, only pyright checks."
    )

    step("TypedDict = a TS object type for a dict you do not control")
    user: UserRecord = {"name": "Ada"}
    print("  user:", user, "  type:", type(user).__name__, "  <- just a dict at runtime")
    bad: UserRecord = {"name": 42}  # type: ignore[typeddict-item]
    print("  no runtime check, either:", bad)
    print("  hints:", typing.get_type_hints(UserRecord))
    note(
        "TypedDict documents JSON-shaped data for the type checker. It validates nothing. Pydantic does."
    )

    step("NamedTuple = a tuple with field names (immutable, unpackable)")
    p = Point(3, 4)
    x, y = p
    print("  p:", p, "  p.x:", p.x, "  unpacked:", x, y, "  p[1]:", p[1], "  default:", Point(1))


if __name__ == "__main__":
    run(main)
