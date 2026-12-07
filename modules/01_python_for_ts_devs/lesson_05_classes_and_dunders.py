"""Lesson 5 -- classes, properties and dunder ("magic") methods.

    uv run python modules/01_python_for_ts_devs/lesson_05_classes_and_dunders.py

A dunder method is how your class plugs into Python syntax: len(x), x + y, `for a in x`, `with x`.
"""

from academy.runner import header, note, run, step


class Money:
    """Cents-based money. No `new` keyword, no `this`: methods take `self` explicitly."""

    currency = "USD"  # a CLASS attribute, shared by every instance (like a static field)

    def __init__(self, cents: int) -> None:  # constructor
        self.cents = cents  # an INSTANCE attribute: created by assignment, no declaration needed

    @property
    def dollars(self) -> float:  # `money.dollars` -- no parentheses, like a TS getter
        return self.cents / 100

    @classmethod
    def from_dollars(cls, dollars: float) -> "Money":  # static factory; `cls` is the class itself
        return cls(round(dollars * 100))

    def __repr__(self) -> str:  # what the REPL / debugger / print(list) shows (like util.inspect)
        return f"Money({self.cents})"

    def __str__(self) -> str:  # what print() and f-strings show (like toString())
        return f"${self.dollars:,.2f}"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Money) and self.cents == other.cents

    def __hash__(
        self,
    ) -> int:  # define __eq__ => you must define __hash__ to be usable in sets/dict keys
        return hash(self.cents)

    def __add__(self, other: "Money") -> "Money":  # the + operator
        return Money(self.cents + other.cents)

    def __lt__(self, other: "Money") -> bool:  # enough for sorted() and min()/max()
        return self.cents < other.cents

    def __bool__(self) -> bool:  # truthiness: zero money is falsy
        return self.cents != 0


class Basket:
    """A container: __len__, __iter__, __getitem__ and __contains__ make it feel built in."""

    def __init__(self, *items: Money) -> None:
        self._items = list(items)  # a leading underscore means "private by convention"

    def __len__(self) -> int:
        return len(self._items)

    def __iter__(self):
        return iter(self._items)

    def __getitem__(self, index: int) -> Money:
        return self._items[index]

    def __contains__(self, item: object) -> bool:
        return item in self._items


class Timer:
    """A context manager: `with` calls __enter__ then ALWAYS __exit__ (like try/finally)."""

    def __enter__(self) -> "Timer":
        print("    enter")
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        print("    exit  (exception:", exc_type.__name__ if exc_type else None, ")")
        return False  # False = do not swallow the exception


def main() -> None:
    header(
        "Lesson 5 - Classes and dunders",
        "Python's operators are just method names with double underscores.",
    )

    step("Creating and printing objects: __repr__ vs __str__")
    price = Money(1999)
    print("  str  :", price, "   repr:", repr(price), "   in a list:", [price, Money(5)])
    print(
        "  property:",
        price.dollars,
        "   classmethod:",
        Money.from_dollars(3.5),
        "   class attr:",
        Money.currency,
    )
    note("Always write __repr__: it is what you see in logs, tracebacks and the debugger.")

    step("Operators: __add__, __eq__, __lt__, __bool__, __hash__")
    total = Money(250) + Money(750)
    print("  Money(250) + Money(750) =", total, "   equal to Money(1000):", total == Money(1000))
    print(
        "  sorted:",
        sorted([Money(300), Money(100), Money(200)]),
        "   max:",
        max(Money(5), Money(9)),
    )
    print(
        "  set dedupes by value:",
        len({Money(1), Money(1), Money(2)}),
        "   bool(Money(0)):",
        bool(Money(0)),
    )

    step("Container protocol: len(), for, [], in")
    basket = Basket(Money(100), Money(250))
    print(
        "  len:",
        len(basket),
        "   first:",
        basket[0],
        "   all:",
        [str(m) for m in basket],
        "   has 250:",
        Money(250) in basket,
    )

    step("Context manager protocol: with ... as ...")
    with Timer():
        print("    inside the block")
    try:
        with Timer():
            raise ValueError("boom")
    except ValueError as exc:
        print("  caught afterwards:", exc)
    note(
        "__exit__ ran even though the block raised. Module 03 builds real ones with @contextmanager."
    )

    step("Everything is public unless you ask nicely; there is no `private` keyword")
    print(
        "  basket._items is reachable:",
        basket._items[:1],
        " (the underscore is a convention, not a lock)",
    )


if __name__ == "__main__":
    run(main)
