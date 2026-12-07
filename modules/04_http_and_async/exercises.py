"""Module 04 -- YOUR exercises. Implement each function, then run:

    uv run academy test 4        # stops at the first failure, with a readable message

Work top to bottom: later exercises reuse earlier ones (fetch_all uses aget_json and
gather_limited; batch_map uses retry_async, RateLimiter and gather_limited).

Habit to build: nothing in here may call ``time.sleep`` or read the wall clock directly. Anything
that waits takes a ``sleep`` argument, anything that measures time takes a ``clock`` argument, and
anything that is random takes an ``rng`` argument. The tests pass fakes, so they finish instantly
and give the same answer on every run -- the same trick you will use on customer code.
"""

from __future__ import annotations

import asyncio
import random
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Any, Generic, TypeVar

import httpx

T = TypeVar("T")
R = TypeVar("R")

# ============================================================================================
# GIVEN (complete -- you do not write these)
# ============================================================================================

# HTTP statuses where "try again" can work. 400/401/403/404/422 are YOUR bug: retrying won't help.
RETRYABLE_STATUSES = frozenset({408, 409, 429, 500, 502, 503, 504, 529})


class HttpFailure(Exception):
    """A non-2xx answer. ``retry_after`` is the server's Retry-After hint in seconds, if any."""

    def __init__(self, status: int, url: str, *, retry_after: float | None = None) -> None:
        super().__init__(f"HTTP {status} from {url}")
        self.status = status
        self.url = url
        self.retry_after = retry_after


class OperationTimeout(Exception):
    """Raised by ``with_timeout`` when the deadline passes."""


@dataclass(frozen=True)
class Settled(Generic[T]):
    """One item's outcome, like an entry of JavaScript's ``Promise.allSettled``.

    Success: ``Settled(value=...)``.  Failure: ``Settled(error=exc)``.
    """

    value: T | None = None
    error: BaseException | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def is_transient(exc: BaseException) -> bool:
    """Is this failure worth retrying? HTTP 408/409/429/5xx, network trouble, our own timeouts."""
    if isinstance(exc, HttpFailure):
        return exc.status in RETRYABLE_STATUSES
    return isinstance(exc, httpx.TransportError | OperationTimeout | TimeoutError)


# --------------------------------------------------------------------------- exercise 1 ----
def get_json(client: httpx.Client, url: str, *, params: dict[str, Any] | None = None) -> Any:
    """GET ``url`` and return the parsed JSON body (synchronous httpx).

    - Pass ``params`` through to httpx (it builds the query string; never glue it on yourself).
    - 2xx -> return ``response.json()``.
    - Any other status -> raise ``HttpFailure(status, url, retry_after=...)`` where ``retry_after``
      is the ``Retry-After`` response header as a float number of seconds, or ``None`` when the
      header is missing or not a plain number.
    - Network errors (``httpx.ConnectError`` ...) are NOT yours to catch: let them propagate.

    Hint: ``response.is_success``, ``response.headers.get("retry-after")`` (header names are
    case-insensitive in httpx).
    """
    raise NotImplementedError("exercise 1: get_json")


# --------------------------------------------------------------------------- exercise 2 ----
async def aget_json(
    client: httpx.AsyncClient, url: str, *, params: dict[str, Any] | None = None
) -> Any:
    """Exactly ``get_json``, but for ``httpx.AsyncClient`` -- you will need an ``await``.

    TypeScript analogy: ``const res = await fetch(url)``. Forget the ``await`` and you get a
    coroutine object back instead of a response (Python even warns "never awaited").
    """
    raise NotImplementedError("exercise 2: aget_json")


# --------------------------------------------------------------------------- exercise 3 ----
async def gather_limited(factories: Sequence[Callable[[], Awaitable[T]]], limit: int) -> list[T]:
    """Run every factory's awaitable, at most ``limit`` at the same time. Results in INPUT order.

    ``factories`` are zero-argument callables (``lambda: fetch(url)``), NOT ready-made coroutines:
    the awaitable is only created when it is allowed to start.

    - ``limit < 1`` -> ``ValueError``.
    - ``[]`` -> ``[]``.
    - Result ``i`` belongs to factory ``i`` even if factory 5 finishes before factory 0.
    - If a factory raises, that exception propagates (same as ``asyncio.gather``).

    Hint: ``asyncio.Semaphore(limit)`` + ``async with sem:`` + ``asyncio.gather``.
    JavaScript has no built-in for this (``p-limit`` is the npm package people reach for).
    """
    raise NotImplementedError("exercise 3: gather_limited")


# --------------------------------------------------------------------------- exercise 4 ----
async def fetch_all(
    client: httpx.AsyncClient, urls: Sequence[str], *, limit: int = 5
) -> list[Settled[Any]]:
    """GET every URL as JSON, at most ``limit`` requests in flight. Result ``i`` is for ``urls[i]``.

    One bad URL must not sink the batch (think ``Promise.allSettled``, not ``Promise.all``):
    an ``HttpFailure`` or ``httpx.HTTPError`` becomes ``Settled(error=exc)`` at that position.
    Any other exception is a bug in OUR code -- let it propagate.

    Reuse ``aget_json`` and ``gather_limited``.
    """
    raise NotImplementedError("exercise 4: fetch_all")


# --------------------------------------------------------------------------- exercise 5 ----
async def retry_async(
    fn: Callable[[], Awaitable[T]],
    *,
    attempts: int = 4,
    base_delay: float = 0.5,
    max_delay: float = 30.0,
    retry_if: Callable[[BaseException], bool] = is_transient,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    rng: Callable[[], float] = random.random,
) -> T:
    """Call ``fn()``; on a transient failure wait (exponential backoff + jitter) and try again.

    Rules (the tests check each one):
    - ``attempts < 1`` -> ``ValueError``. ``attempts`` counts calls, so 1 means "never retry".
    - Success -> return the value immediately.
    - ``Exception`` where ``retry_if(exc)`` is False -> raise it at once, without sleeping.
    - Failed the last attempt -> raise that LAST exception unchanged (no wrapping).
    - Before retry number ``n`` (``n = 0`` for the first retry) compute
          ceiling = min(max_delay, base_delay * 2**n)
          wait    = rng() * ceiling                     # "full jitter": uniform in [0, ceiling]
      and ``await sleep(wait)``. Call ``rng()`` exactly once per wait.
    - If the exception has a not-None ``retry_after`` attribute (see ``HttpFailure``) the server
      told us how long to wait: use ``max(wait, exc.retry_after)``.
    - Catch ``Exception`` only. ``asyncio.CancelledError`` is a ``BaseException`` on purpose:
      it must sail straight through, or you can never cancel a task that is retrying.

    Never call ``time.sleep`` or ``asyncio.sleep`` directly -- always the injected ``sleep``.
    """
    raise NotImplementedError("exercise 5: retry_async")


# --------------------------------------------------------------------------- exercise 6 ----
async def with_timeout(fn: Callable[[], Awaitable[T]], seconds: float) -> T:
    """Run ``fn()`` but give up after ``seconds``.

    - Finished in time -> return its value.
    - Deadline passed -> the work is CANCELLED (its ``finally`` blocks run) and you raise
      ``OperationTimeout(f"timed out after {seconds}s")``.
    - If ``fn`` itself raises a ``TimeoutError`` of its own (say a lower layer timed out), that is
      NOT our deadline: let it propagate unchanged. Hint: ``async with asyncio.timeout(s) as cm``
      and ``cm.expired()`` tell the two apart.
    """
    raise NotImplementedError("exercise 6: with_timeout")


# --------------------------------------------------------------------------- exercise 7 ----
class RateLimiter:
    """Allow at most ``rate_per_second`` acquisitions per second, evenly spaced.

    A concurrency limit ("5 at a time") is NOT a rate limit ("60 per minute"): fast calls finish
    quickly, so 5 at a time can still be 600 per minute. LLM APIs meter requests (and tokens)
    per minute, so you need both.

    Algorithm (one "next free slot" number, no timers, no background task):
        now  = clock()
        slot = max(now, self._next_free)      # when THIS caller may go
        self._next_free = slot + interval     # reserve it for the next caller
        wait = slot - now
        if wait > 0: await sleep(wait)

    The reservation (the read AND the write of ``_next_free``) must happen BEFORE the first
    ``await``. asyncio only switches tasks at ``await``, so that makes it atomic without a lock --
    and it is what keeps ten simultaneous callers from all choosing the same slot.
    Idle time is not banked: after a long pause the next caller goes at once, but the one after it
    still waits one interval (no burst).
    """

    def __init__(
        self,
        rate_per_second: float,
        *,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        if rate_per_second <= 0:
            raise ValueError("rate_per_second must be > 0")
        self.interval = 1.0 / rate_per_second
        self._clock = clock
        self._sleep = sleep
        self._next_free = 0.0

    async def acquire(self) -> None:
        raise NotImplementedError("exercise 7: RateLimiter.acquire")


# --------------------------------------------------------------------------- exercise 8 ----
async def batch_map(
    items: Sequence[T],
    fn: Callable[[T], Awaitable[R]],
    *,
    concurrency: int = 8,
    limiter: RateLimiter | None = None,
    attempts: int = 1,
    sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    rng: Callable[[], float] = random.random,
    on_done: Callable[[int, Settled[R]], None] | None = None,
) -> list[Settled[R]]:
    """The fan-out worker: apply ``fn`` to every item, bounded, paced, retried, never aborting.

    For each item (position ``i``):
      1. wait for a free slot -- at most ``concurrency`` items are in flight (``gather_limited``)
      2. every ATTEMPT starts with ``await limiter.acquire()`` when a limiter was given. Retries
         spend rate budget too, so the acquire belongs INSIDE the retried function.
      3. call ``fn(item)`` through ``retry_async`` (pass ``attempts``, ``sleep`` and ``rng`` on)
      4. success -> ``Settled(value=...)``; ``Exception`` -> ``Settled(error=exc)``
      5. call ``on_done(i, settled)`` (if given) as soon as item ``i`` has finished

    Return the outcomes in INPUT order. One bad document never stops the other 999.
    """
    raise NotImplementedError("exercise 8: batch_map")
