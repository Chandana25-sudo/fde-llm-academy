"""Lesson 2 -- list, dict, set, tuple, unpacking and comprehensions.

uv run python modules/01_python_for_ts_devs/lesson_02_data_structures.py
"""

from academy.runner import header, note, run, step


def main() -> None:
    header(
        "Lesson 2 - Data structures",
        "Four containers cover 95% of Python you will read at a customer.",
    )

    step("list = Array. Slicing replaces .slice(); negative indexes count from the end")
    nums = [10, 20, 30, 40, 50]
    nums.append(60)  # push
    print("  nums[0], nums[-1]:", nums[0], nums[-1])  # nums.at(-1) in modern JS
    print("  nums[1:4]  :", nums[1:4], "   nums[::2]:", nums[::2], "   nums[::-1]:", nums[::-1])
    print("  len(nums)  :", len(nums), "   30 in nums:", 30 in nums)
    note(
        "list.sort() sorts IN PLACE and returns None. sorted(xs) returns a NEW list (like toSorted())."
    )

    step("dict = object / Map, in insertion order. Keys can be any hashable value")
    plan = {"name": "pro", "seats": 25}
    plan["active"] = True
    print("  keys  :", list(plan), "   items:", list(plan.items()))
    print("  merge :", {**plan, "seats": 30}, "  (spread: {...plan, seats: 30})")
    print("  union :", plan | {"seats": 40}, "  (Python 3.9+: the | operator)")
    point = {(0, 0): "origin", (1, 2): "a point"}  # tuple keys: impossible in a JS object
    print("  tuple keys work:", point[(1, 2)])

    step("set = Set (and it has real set algebra)")
    a, b = {1, 2, 3, 4}, {3, 4, 5}
    print("  a & b:", a & b, "  a | b:", a | b, "  a - b:", a - b, "  a ^ b:", a ^ b)
    print(
        "  dedupe (order NOT guaranteed):",
        set([3, 1, 3, 2]),
        "  | keep order:",
        list(dict.fromkeys([3, 1, 3, 2])),
    )
    note(
        "{} is an empty DICT. An empty set is set().  Sets and dict keys need hashable (immutable) items."
    )

    step("tuple = a fixed record; unpacking = destructuring")
    pair = (1, "one")
    number, word = pair
    first, *middle, last = [
        1,
        2,
        3,
        4,
        5,
    ]  # array rest in JS: [first, ...middle, last] is a SyntaxError!
    print("  number, word  :", number, word)
    print("  first, middle, last:", first, middle, last)
    x, y = 1, 2
    x, y = y, x  # swap without a temp variable
    print("  swapped       :", x, y)
    for key, value in plan.items():  # unpack in a for loop (Object.entries)
        print(f"  {key} = {value}")

    step("Comprehensions: filter + map in one expression")
    words = ["apple", "Avocado", "banana", "blueberry", "cherry"]
    print("  list :", [w.lower() for w in words if w.startswith(("a", "A"))])
    print("  dict :", {w: len(w) for w in words if len(w) > 5})
    print("  set  :", {w[0].lower() for w in words})
    print(
        "  gen  :", sum(len(w) for w in words), "  (parentheses = lazy generator; nothing is built)"
    )
    note("TS: words.filter(w => w.startsWith('a')).map(w => w.toLowerCase())")
    note(
        "Two `for` clauses are allowed, but if you need three lines to read it, write a loop instead."
    )


if __name__ == "__main__":
    run(main)
