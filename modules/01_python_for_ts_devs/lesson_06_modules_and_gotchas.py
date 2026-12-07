"""Lesson 6 -- modules, virtual environments and the classic gotchas.

uv run python modules/01_python_for_ts_devs/lesson_06_modules_and_gotchas.py
"""

import copy
import sys
from pathlib import Path

from academy.runner import header, note, run, step


def main() -> None:
    header(
        "Lesson 6 - Modules, venvs and gotchas",
        "Where Python looks for code, and five ways it surprises you.",
    )

    step("Where am I running? (a virtual environment is node_modules, one per project)")
    in_venv = sys.prefix != sys.base_prefix
    print("  python    :", Path(sys.executable).name, sys.version.split()[0])
    print("  in a venv :", in_venv, "   <- uv run creates and uses .venv for you")
    print("  this file :", Path(__file__).name, "   __name__ =", __name__)
    note(
        "`if __name__ == '__main__':` runs only when the file is executed, not when it is imported."
    )

    step("Imports: a module is a file; a package is a folder; imports are cached")
    import json as json_module  # `import x as y` -- aliases are common (np, pd)
    from collections import Counter  # `from x import y` -- like { y } from 'x'

    print("  json_module.dumps:", json_module.dumps({"a": [1, 2]}))
    print("  Counter('banana'):", Counter("banana").most_common(2))
    print(
        "  already imported?:", "collections" in sys.modules, "  (a second import is a dict lookup)"
    )
    print("  search path starts with:", Path(sys.path[0]).name or "<cwd>")
    note(
        "Never name your own file json.py, random.py or typing.py: it shadows the standard library."
    )

    step("Gotcha 1: shallow copy shares inner objects")
    original = {"tags": ["a"], "owner": {"name": "Ada"}}
    shallow, deep = copy.copy(original), copy.deepcopy(original)
    original["tags"].append("b")
    print("  shallow sees the change:", shallow["tags"], "   deep does not:", deep["tags"])
    note(
        "dict(d), d.copy(), list(xs) and xs[:] are all SHALLOW (like {...d} in JS). Use copy.deepcopy."
    )

    step("Gotcha 2: / is always float division; // floors (toward negative infinity)")
    print("  7 / 2 =", 7 / 2, "   7 // 2 =", 7 // 2, "   -7 // 2 =", -7 // 2, "   -7 % 3 =", -7 % 3)
    print(
        "  0.1 + 0.2 =",
        0.1 + 0.2,
        "   round(2.5) =",
        round(2.5),
        "   round(3.5) =",
        round(3.5),
        "(banker's rounding)",
    )
    note("Money: use integer cents or decimal.Decimal, never float. Python ints never overflow.")

    step("Gotcha 3: methods that mutate return None")
    nums = [3, 1, 2]
    print(
        "  nums.sort() ->",
        nums.sort(),
        "  now nums =",
        nums,
        "   sorted() returns a new list: ",
        sorted([3, 1, 2]),
    )
    note("`xs = xs.sort()` silently sets xs to None. Same for append, extend, reverse, update.")

    step("Gotcha 4: strings are immutable, and iterating one gives characters")
    word = "héllo"
    print(
        "  len:",
        len(word),
        "  bytes:",
        len(word.encode()),
        "  list('ab'):",
        list("ab"),
        "  'abc'[::-1]:",
        "abc"[::-1],
    )

    step("Gotcha 5: `is` on numbers and strings works by accident")
    a, b = int("1000"), int("1000")
    print(
        "  a == b:",
        a == b,
        "   a is b:",
        a is b,
        "  <- identity of equal numbers is an implementation detail",
    )
    note("Rule: `is` only for None / True / False. Everything else is ==.")


if __name__ == "__main__":
    run(main)
