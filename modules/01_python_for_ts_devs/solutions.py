"""Module 01 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare."""

from __future__ import annotations

import copy
import functools
import re
import time
from collections import Counter
from collections.abc import Callable, Hashable, Iterable, Iterator, Mapping
from itertools import islice
from typing import Any, TypeVar

T = TypeVar("T")
K = TypeVar("K", bound=Hashable)


# --------------------------------------------------------------------------- exercise 1 ----
def dedupe_keep_order(items: Iterable[T], *, key: Callable[[T], Hashable] | None = None) -> list[T]:
    """First occurrence wins; a `seen` set gives O(1) membership checks."""
    seen: set[Hashable] = set()
    result: list[T] = []
    for item in items:
        marker = item if key is None else key(item)
        if marker not in seen:
            seen.add(marker)
            result.append(item)
    return result


# --------------------------------------------------------------------------- exercise 2 ----
def group_by(items: Iterable[T], key: Callable[[T], K]) -> dict[K, list[T]]:
    """setdefault creates the list the first time a key is seen (dicts keep insertion order)."""
    groups: dict[K, list[T]] = {}
    for item in items:
        groups.setdefault(key(item), []).append(item)
    return groups


# --------------------------------------------------------------------------- exercise 3 ----
_WORD = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)*")


def word_frequencies(text: str, *, top: int | None = None) -> list[tuple[str, int]]:
    counts = Counter(_WORD.findall(text.lower()))
    # Sort by count DESC, then word ASC. Counter.most_common() would leave ties in arbitrary order.
    ranked = sorted(counts.items(), key=lambda pair: (-pair[1], pair[0]))
    return ranked if top is None else ranked[:top]


# --------------------------------------------------------------------------- exercise 4 ----
def flatten(nested: Iterable[Any]) -> list[Any]:
    flat: list[Any] = []
    for item in nested:
        if isinstance(item, (list, tuple)):  # NOT str: a str is iterable and contains strs
            flat.extend(flatten(item))
        else:
            flat.append(item)
    return flat


# --------------------------------------------------------------------------- exercise 5 ----
def merge_dicts(*dicts: Mapping[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for current in dicts:
        for key, value in current.items():
            if isinstance(value, Mapping) and isinstance(result.get(key), dict):
                result[key] = merge_dicts(result[key], value)
            else:
                # deepcopy so the result never aliases a nested dict/list owned by the caller
                result[key] = copy.deepcopy(value)
    return result


# --------------------------------------------------------------------------- exercise 6 ----
_INT = re.compile(r"-?\d+")
_FLOAT = re.compile(r"-?\d+\.\d+")


def _convert(raw: str) -> Any:
    lowered = raw.lower()
    if lowered == "true":
        return True
    if lowered == "false":
        return False
    if lowered in {"null", "none"}:
        return None
    if _INT.fullmatch(raw):
        return int(raw)
    if _FLOAT.fullmatch(raw):
        return float(raw)
    if len(raw) >= 2 and raw.startswith('"') and raw.endswith('"'):
        return raw[1:-1]
    return raw


def parse_key_values(text: str) -> dict[str, Any]:
    parsed: dict[str, Any] = {}
    for item in re.split(r"[,\n]", text):
        item = item.strip()
        if not item:
            continue
        key, separator, value = item.partition("=")  # partition splits on the FIRST "=" only
        if not separator:
            raise ValueError(f"expected key=value, got {item!r}")
        key = key.strip().lower()
        if not key:
            raise ValueError(f"empty key in {item!r}")
        parsed[key] = _convert(value.strip())
    return parsed


# --------------------------------------------------------------------------- exercise 7 ----
def chunked(items: Iterable[T], size: int) -> Iterator[list[T]]:
    if size < 1:
        raise ValueError(f"size must be >= 1, got {size}")
    iterator = iter(items)  # iter() so islice consumes ONE shared stream, not a fresh copy
    while chunk := list(islice(iterator, size)):  # walrus: assign and test in one expression
        yield chunk


# --------------------------------------------------------------------------- exercise 8 ----
def retry(
    attempts: int = 3,
    *,
    on: tuple[type[BaseException], ...] = (Exception,),
    delay: float = 0.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    if attempts < 1:
        raise ValueError(f"attempts must be >= 1, got {attempts}")

    def decorator(fn: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(fn)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            for attempt in range(1, attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except on:
                    if attempt == attempts:
                        raise  # out of attempts: re-raise the ORIGINAL exception, traceback intact
                    sleep(delay)
            raise AssertionError("unreachable")  # keeps type checkers happy

        return wrapper

    return decorator
