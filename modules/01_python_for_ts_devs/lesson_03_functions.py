"""Lesson 3 -- functions: *args, **kwargs, keyword-only, defaults, and closures.

uv run python modules/01_python_for_ts_devs/lesson_03_functions.py
"""

from academy.runner import header, note, run, step


def describe(name, /, greeting="Hello", *tags, punctuation="!", **extra):
    """`/` ends positional-only, `*tags` collects the rest, `punctuation` is keyword-ONLY."""
    return f"{greeting}, {name}{punctuation} tags={tags} extra={extra}"


def add_item_buggy(item, bucket=[]):  # noqa: B006  (the trap, on purpose)
    bucket.append(item)
    return bucket


def add_item(item, bucket=None):
    bucket = [] if bucket is None else bucket  # a NEW list on every call
    bucket.append(item)
    return bucket


def make_counters_buggy():
    return [lambda: i for i in range(3)]  # noqa: B023  (the trap: all lambdas share ONE `i`)


def make_counters():
    return [lambda i=i: i for i in range(3)]  # default arg freezes the value NOW


def make_multiplier(factor):
    def multiply(x):
        return x * factor  # `factor` is captured from the enclosing scope (a closure)

    return multiply


def main() -> None:
    header(
        "Lesson 3 - Functions",
        "Arguments are richer than in TypeScript; defaults have one nasty trap.",
    )

    step("Positional, keyword, *args, **kwargs, keyword-only")
    print(" ", describe("Ada"))
    print(" ", describe("Ada", "Hi", "vip", "beta", punctuation="?", plan="pro"))
    note(
        "TS: function f(name, greeting = 'Hello', ...tags). Python adds **kwargs and keyword-only args."
    )
    print("  describe(name='Ada') ->", end=" ")
    try:
        describe(name="Ada")  # pyright: ignore[reportCallIssue]  (on purpose: shows the TypeError)
    except TypeError as exc:
        print("TypeError:", exc)

    step("Call-site unpacking is the spread operator for arguments")
    args, kwargs = ("Bob", "Hey"), {"punctuation": ".", "team": "blue"}
    print(" ", describe(*args, **kwargs), "  <- f(...args, ...) and {...kwargs}")

    step("THE TRAP: a mutable default is created once, when `def` runs")
    print(
        "  buggy:", add_item_buggy("a"), add_item_buggy("b"), "  <- the second call remembers 'a'"
    )
    print("  fixed:", add_item("a"), add_item("b"))
    note("Rule: never use [], {} or set() as a default. Use None and build the value inside.")

    step("Closures capture VARIABLES, not values (late binding)")
    print("  buggy:", [f() for f in make_counters_buggy()], "  <- all three see the final i")
    print("  fixed:", [f() for f in make_counters()])
    double, triple = make_multiplier(2), make_multiplier(3)
    print("  make_multiplier(2)(10), make_multiplier(3)(10):", double(10), triple(10))
    note(
        "Same gotcha exists in JS with `var`; `let` fixed it there. Python has no per-iteration scope."
    )

    step("Functions are objects: pass them, store them, inspect them")
    handlers = {"double": double, "triple": triple}
    print(
        "  ",
        {name: fn(7) for name, fn in handlers.items()},
        "  ",
        double.__name__,
        double.__closure__ is not None,
    )
    print("  sorted by key function:", sorted(["bb", "a", "ccc"], key=len, reverse=True))


if __name__ == "__main__":
    run(main)
