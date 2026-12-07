"""Module 01 -- YOUR exercises. Implement each function, then run:

    uv run academy test 1        # stops at the first failure, with a readable message

Work top to bottom (easy to hard). Stuck? Read the hint under the function, re-read the matching
section of README.md, and only then peek at solutions.py.

These are plain Python functions: no API, no client. The TypeScript equivalent is in each docstring.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping
from typing import Any, TypeVar

T = TypeVar("T")
K = TypeVar("K", bound=Hashable)


# --------------------------------------------------------------------------- exercise 1 ----
def dedupe_keep_order(items: Iterable[T], *, key: Callable[[T], Hashable] | None = None) -> list[T]:
    """Remove duplicates, keeping the FIRST occurrence of each item and the original order.

        dedupe_keep_order([3, 1, 3, 2, 1])                       == [3, 1, 2]
        dedupe_keep_order(["a", "A", "b"], key=str.lower)        == ["a", "b"]

    ``key`` (keyword-only) says what "the same" means: two items are duplicates when
    ``key(item)`` is equal. With no key, the items themselves are compared.

    TS: ``[...new Set(items)]`` -- but a Set has no ``key`` option. In Python ``set(items)`` would
    also lose the ORDER, so keep a ``seen`` set next to a result list.
    """
    raise NotImplementedError("exercise 1: dedupe_keep_order")


# --------------------------------------------------------------------------- exercise 2 ----
def group_by(items: Iterable[T], key: Callable[[T], K]) -> dict[K, list[T]]:
    """Group items into a dict of lists, keyed by ``key(item)``.

        group_by(["apple", "avocado", "banana"], key=lambda s: s[0])
        == {"a": ["apple", "avocado"], "b": ["banana"]}

    Groups appear in the order their key was FIRST seen; items keep their input order.
    Return a plain ``dict`` (not a ``defaultdict``): reading a missing key must raise KeyError.

    TS: ``Object.groupBy(items, fn)``. Hint: ``dict.setdefault(k, [])`` or a ``defaultdict(list)``
    that you convert at the end.
    """
    raise NotImplementedError("exercise 2: group_by")


# --------------------------------------------------------------------------- exercise 3 ----
def word_frequencies(text: str, *, top: int | None = None) -> list[tuple[str, int]]:
    """Count the words in ``text``: case-insensitive, punctuation ignored.

    A word is a run of letters/digits, optionally joined by single apostrophes, so "don't" is
    ONE word but a quote mark around a word is not part of it. Use
    ``re.findall(r"[a-z0-9]+(?:'[a-z0-9]+)*", text.lower())``.

    Return ``[(word, count), ...]`` sorted by count DESCENDING, then word ASCENDING (so the output
    is deterministic). ``top`` keeps only the first N entries (``None`` keeps all).

        word_frequencies("The cat. The dog! the END", top=2) == [("the", 3), ("cat", 1)]

    Hint: ``collections.Counter`` plus ``sorted(..., key=lambda pair: (-pair[1], pair[0]))``.
    """
    raise NotImplementedError("exercise 3: word_frequencies")


# --------------------------------------------------------------------------- exercise 4 ----
def flatten(nested: Iterable[Any]) -> list[Any]:
    """Flatten arbitrarily nested lists and tuples into one flat list (depth-first, in order).

        flatten([1, [2, [3, (4, 5)]], "ab"]) == [1, 2, 3, 4, 5, "ab"]

    Only ``list`` and ``tuple`` are opened up. Strings are NOT: ``"ab"`` stays one item (a string
    is iterable, so a careless ``isinstance(x, Iterable)`` check recurses forever). Dicts and sets
    are single items too. The input must not be modified.

    TS: ``arr.flat(Infinity)``. Hint: a small recursive helper, or a loop with an explicit stack.
    """
    raise NotImplementedError("exercise 4: flatten")


# --------------------------------------------------------------------------- exercise 5 ----
def merge_dicts(*dicts: Mapping[str, Any]) -> dict[str, Any]:
    """Merge dicts left to right; LATER ones win. Nested dicts are merged key by key.

        merge_dicts({"a": 1, "net": {"host": "x", "port": 80}},
                    {"net": {"port": 443}, "b": 2})
        == {"a": 1, "net": {"host": "x", "port": 443}, "b": 2}

    Rules:
      * if both values are dicts, merge them recursively
      * otherwise the later value replaces the earlier one (``None`` counts as a value)
      * NEVER modify the inputs, and the result must not share nested dicts with them
        (``copy.deepcopy`` is your friend)
      * ``merge_dicts()`` with no arguments returns ``{}``

    TS: ``{...defaults, ...overrides}`` is only a SHALLOW merge; this is the deep version. Typical
    use: ``merge_dicts(DEFAULTS, customer_config, cli_overrides)``.
    """
    raise NotImplementedError("exercise 5: merge_dicts")


# --------------------------------------------------------------------------- exercise 6 ----
def parse_key_values(text: str) -> dict[str, Any]:
    """Parse ``"name=Acme, seats=25, ratio=0.5, active=true"`` into a dict with real types.

    Rules:
      * items are separated by commas OR newlines; blank items are skipped
      * split each item on the FIRST ``=``; strip whitespace around key and value
      * keys are lowercased; an empty key -> ``ValueError``
      * an item without ``=`` -> ``ValueError(f"expected key=value, got {item!r}")``
      * values: ``true``/``false`` (any case) -> bool; ``null``/``none`` (any case) -> None;
        text matching ``-?\\d+`` -> int; text matching ``-?\\d+\\.\\d+`` -> float; a value wrapped
        in double quotes -> the text inside (stays a str, even if it looks like a number);
        anything else -> the stripped str. (An empty value is the empty string.)
      * if a key repeats, the LAST one wins

        parse_key_values('Name=Acme, seats=25\\nactive=TRUE, note="42"')
        == {"name": "Acme", "seats": 25, "active": True, "note": "42"}

    Hint: ``re.fullmatch`` for the int/float rules. Do not use ``float()`` blindly: it accepts
    "nan" and "inf", and ``int()`` accepts "1_000".
    """
    raise NotImplementedError("exercise 6: parse_key_values")


# --------------------------------------------------------------------------- exercise 7 ----
def chunked(items: Iterable[T], size: int) -> Iterator[list[T]]:
    """Yield successive lists of at most ``size`` items. A GENERATOR: lazy, one chunk at a time.

        list(chunked(range(5), 2)) == [[0, 1], [2, 3], [4]]
        list(chunked([], 3))       == []

    * It must work on any iterable, including infinite ones (``itertools.count()``), and must not
      read more of the input than the chunk it is about to yield -- so no ``list(items)`` up front.
    * ``size < 1`` -> ``ValueError`` (it is fine for the error to appear when iteration starts).

    Use case: sending 10,000 records to an API 100 at a time. Hint: ``itertools.islice`` on an
    ``iter(items)`` in a ``while True`` loop, or fill a list and ``yield`` it when it is full.
    """
    raise NotImplementedError("exercise 7: chunked")


# --------------------------------------------------------------------------- exercise 8 ----
def retry(
    attempts: int = 3,
    *,
    on: tuple[type[BaseException], ...] = (Exception,),
    delay: float = 0.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Decorator FACTORY: ``@retry(attempts=3, on=(ConnectionError,), delay=0.5)``.

    The decorated function is called up to ``attempts`` times in total:
      * it returns as soon as one call succeeds (return that value)
      * if it raises one of the exception types in ``on``, call ``sleep(delay)`` and try again,
        but do NOT sleep after the final attempt
      * after the last failed attempt, re-raise THAT exception unchanged (no wrapping)
      * an exception that is not in ``on`` propagates immediately, with no retry
      * arguments and the return value pass through (``*args, **kwargs``)
      * keep the original ``__name__`` and ``__doc__`` (``functools.wraps``)
      * ``attempts < 1`` -> ``ValueError`` as soon as ``retry(...)`` is called

    ``sleep`` is a parameter so tests can pass a fake instead of really waiting -- the same
    "inject the dependency" habit you will use for clients in the LLM modules.

    Shape: three nested functions: ``retry`` -> ``decorator(fn)`` -> ``wrapper(*args, **kwargs)``.
    Lesson 4 shows the same shape in ``repeat``.
    """
    raise NotImplementedError("exercise 8: retry")
