"""Lesson 4 -- decorators and generators: the two features you will see in every codebase.

uv run python modules/01_python_for_ts_devs/lesson_04_decorators_and_generators.py
"""

import functools
import itertools
import time
from collections.abc import Callable, Iterator

from academy.runner import header, note, run, step


def timed(fn: Callable) -> Callable:
    """A decorator is a function that takes a function and returns a (wrapped) function."""

    @functools.wraps(
        fn
    )  # keeps fn.__name__ and fn.__doc__ -- forget this and debugging gets harder
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:  # runs even when fn raises
            wrapper.last_seconds = time.perf_counter() - start  # pyright: ignore[reportAttributeAccessIssue]

    wrapper.last_seconds = 0.0  # pyright: ignore[reportAttributeAccessIssue]  (functions can carry attributes)
    return wrapper


def repeat(times: int):
    """A decorator WITH arguments is a function that returns a decorator (three levels deep)."""

    def decorator(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            return [fn(*args, **kwargs) for _ in range(times)]

        return wrapper

    return decorator


@timed
def slow_sum(n: int) -> int:
    """Add the first n numbers."""
    return sum(range(n))


@repeat(times=3)
def roll() -> str:
    return "dice"


def count_up(limit: int) -> Iterator[int]:
    """A generator function: `yield` makes it lazy. Nothing runs until someone asks."""
    print("    (generator body starts)")
    n = 1
    while n <= limit:
        yield n
        n += 1
    print("    (generator body ends)")


def main() -> None:
    header(
        "Lesson 4 - Decorators and generators",
        "Functions that wrap functions, and functions that pause.",
    )

    step("@timed is just  slow_sum = timed(slow_sum)")
    print("  result:", slow_sum(100_000), "  name:", slow_sum.__name__, "  doc:", slow_sum.__doc__)
    print("  measured something:", slow_sum.last_seconds > 0)
    note(
        "The same trick is behind @app.get('/x') in FastAPI, @pytest.fixture, @retry, @functools.cache."
    )

    step("A decorator that takes arguments: @repeat(times=3)")
    print("  roll() ->", roll())
    note("@repeat(times=3) first CALLS repeat(3), then applies the returned decorator to roll.")

    step("functools.cache: a decorator you get for free")
    calls = []

    @functools.cache
    def square(n: int) -> int:
        calls.append(n)
        return n * n

    print(
        "  square(4), square(4), square(5) ->",
        square(4),
        square(4),
        square(5),
        "  real calls:",
        calls,
    )

    step("Generators are lazy: the body runs only when you ask for the next value")
    gen = count_up(2)
    print("  created the generator... nothing printed yet:", type(gen).__name__)
    for n in gen:
        print("  got", n)
    print("  list(gen) after the loop:", list(gen))
    note(
        "A generator is single-use: once exhausted it stays EMPTY. Call the function again for a fresh one."
    )

    step("Why laziness matters: infinite sequences and huge files")
    evens = (n for n in itertools.count() if n % 2 == 0)  # generator expression: never ends
    print("  first five evens:", list(itertools.islice(evens, 5)))
    note("Reading a 10 GB log with `for line in file` uses almost no memory for the same reason.")


if __name__ == "__main__":
    run(main)
