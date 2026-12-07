"""Module 04 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare.

The thread running through every answer: *time and randomness are arguments*. ``sleep``, ``clock``
and ``rng`` are injected, so the tests finish instantly and a retry schedule can be asserted
exactly instead of "roughly, usually".
"""

from __future__ import annotations

import asyncio
import random
import time
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from functools import partial
from typing import Any, Generic, TypeVar

import httpx

T = TypeVar("T")
R = TypeVar("R")

# ============================================================================================
# GIVEN (identical to exercises.py)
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
def _retry_after_seconds(response: httpx.Response) -> float | None:
    """Retry-After may also be an HTTP date; we only honour the plain-seconds form."""
    raw = response.headers.get("retry-after")
    if raw is None:
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def get_json(client: httpx.Client, url: str, *, params: dict[str, Any] | None = None) -> Any:
    response = client.get(url, params=params)
    if not response.is_success:
        raise HttpFailure(response.status_code, url, retry_after=_retry_after_seconds(response))
    return response.json()


# --------------------------------------------------------------------------- exercise 2 ----
async def aget_json(
    client: httpx.AsyncClient, url: str, *, params: dict[str, Any] | None = None
) -> Any:
    response = await client.get(url, params=params)  # the only difference: `await`
    if not response.is_success:
        raise HttpFailure(response.status_code, url, retry_after=_retry_after_seconds(response))
    return response.json()


# --------------------------------------------------------------------------- exercise 3 ----
async def gather_limited(factories: Sequence[Callable[[], Awaitable[T]]], limit: int) -> list[T]:
    if limit < 1:
        raise ValueError("limit must be >= 1")
    semaphore = asyncio.Semaphore(limit)

    async def run_one(factory: Callable[[], Awaitable[T]]) -> T:
        async with semaphore:  # at most `limit` bodies are inside this block at once
            return await factory()  # the awaitable is created only once we hold a slot

    # gather() returns results in the order of its arguments, whatever order they finish in.
    return list(await asyncio.gather(*(run_one(f) for f in factories)))


# --------------------------------------------------------------------------- exercise 4 ----
async def fetch_all(
    client: httpx.AsyncClient, urls: Sequence[str], *, limit: int = 5
) -> list[Settled[Any]]:
    async def one(url: str) -> Settled[Any]:
        try:
            return Settled(value=await aget_json(client, url))
        except (HttpFailure, httpx.HTTPError) as exc:  # expected trouble -> data, not a crash
            return Settled(error=exc)

    return await gather_limited([partial(one, url) for url in urls], limit)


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
    if attempts < 1:
        raise ValueError("attempts must be >= 1")
    for attempt in range(attempts):
        try:
            return await fn()
        except Exception as exc:  # NOT BaseException: CancelledError must escape
            is_last = attempt == attempts - 1
            if is_last or not retry_if(exc):
                raise
            ceiling = min(max_delay, base_delay * 2**attempt)
            wait = rng() * ceiling  # full jitter: spreads retries so clients don't stampede
            hint = getattr(exc, "retry_after", None)
            if hint is not None:
                wait = max(wait, hint)  # the server knows its own recovery time better than we do
            await sleep(wait)
    raise AssertionError("unreachable")  # the loop always returns or raises


# --------------------------------------------------------------------------- exercise 6 ----
async def with_timeout(fn: Callable[[], Awaitable[T]], seconds: float) -> T:
    timeout = asyncio.timeout(seconds)
    try:
        async with timeout:
            return await fn()
    except TimeoutError:
        if timeout.expired():  # OUR deadline fired (it cancelled fn, then raised TimeoutError)
            raise OperationTimeout(f"timed out after {seconds}s") from None
        raise  # fn raised its own TimeoutError: not ours to translate


# --------------------------------------------------------------------------- exercise 7 ----
class RateLimiter:
    """Allow at most ``rate_per_second`` acquisitions per second, evenly spaced."""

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
        now = self._clock()
        slot = max(now, self._next_free)
        self._next_free = slot + self.interval  # reserve BEFORE awaiting: atomic in asyncio
        wait = slot - now
        if wait > 0:
            await self._sleep(wait)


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
    async def settle(index: int, item: T) -> Settled[R]:
        async def attempt() -> R:
            if limiter is not None:
                await limiter.acquire()  # every attempt, retries included, spends rate budget
            return await fn(item)

        try:
            settled: Settled[R] = Settled(
                value=await retry_async(attempt, attempts=attempts, sleep=sleep, rng=rng)
            )
        except Exception as exc:  # one bad item becomes data; CancelledError still escapes
            settled = Settled(error=exc)
        if on_done is not None:
            on_done(index, settled)
        return settled

    # partial() binds i and x NOW. (A bare lambda in a loop would see only the last values.)
    jobs = [partial(settle, i, item) for i, item in enumerate(items)]
    return await gather_limited(jobs, concurrency)
