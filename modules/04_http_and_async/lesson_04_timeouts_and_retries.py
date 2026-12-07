"""Lesson 4 -- timeouts, backoff with jitter, and retrying a flaky API (with tenacity).

    uv run python modules/04_http_and_async/lesson_04_timeouts_and_retries.py

We never really wait: every retry takes a ``sleep`` function, and here it is a fake that just
writes the requested delay down. That is also how the exercise tests assert a retry schedule.
"""

from __future__ import annotations

import asyncio
import random

import httpx
from tenacity import (
    AsyncRetrying,
    retry_if_exception,
    stop_after_attempt,
    wait_random_exponential,
)

from academy.runner import header, note, run, step


async def demo_timeouts() -> None:
    step("1. Timeouts: every network call needs one (no timeout = a hung worker forever)")

    async def never_answers() -> None:
        await asyncio.Event().wait()  # waits until the heat death of the universe

    try:
        async with asyncio.timeout(0.05):  # 3.11+: cancels the block when time is up
            await never_answers()
    except TimeoutError:
        print("  asyncio.timeout(0.05): TimeoutError, the awaited work was cancelled")
    try:
        await asyncio.wait_for(never_answers(), timeout=0.05)  # older spelling, same idea
    except TimeoutError:
        print("  asyncio.wait_for(...): TimeoutError as well")
    note("Prefer `asyncio.timeout`: it wraps a whole block of awaits, not just one call.")


def show_schedule() -> None:
    step("2. The backoff schedule: the ceiling doubles; jitter picks a random point under it")
    rng = random.Random(7)  # seeded, so you see the same numbers every run
    print("  retry#  ceiling (base 0.5s, cap 30s)   full jitter = rng() * ceiling")
    for n in range(7):
        ceiling = min(30.0, 0.5 * 2**n)
        print(f"  {n + 1:>5}   {ceiling:>8.1f}s                    {rng.random() * ceiling:>8.2f}s")
    note("Without jitter, 1,000 workers that failed together retry together, forever.")


class Flaky:
    """A pretend API: fails with the scripted statuses, then succeeds."""

    def __init__(self, *statuses: int) -> None:
        self.statuses = list(statuses)
        self.calls = 0

    async def __call__(self) -> str:
        self.calls += 1
        if self.statuses:
            status = self.statuses.pop(0)
            raise httpx.HTTPStatusError(
                f"HTTP {status}",
                request=httpx.Request("GET", "https://api.example.test"),
                response=httpx.Response(status),
            )
        return "200 OK"


def worth_retrying(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in {408, 409, 429, 500, 502, 503, 504, 529}
    return isinstance(exc, httpx.TransportError)


async def demo_tenacity() -> None:
    step("3. tenacity: the library everyone uses for this (already installed)")
    waits: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        waits.append(round(seconds, 2))  # record instead of waiting

    api = Flaky(503, 429, 503)  # three failures, then fine
    async for attempt in AsyncRetrying(
        stop=stop_after_attempt(5),
        wait=wait_random_exponential(multiplier=0.5, max=30),  # = full jitter
        retry=retry_if_exception(worth_retrying),
        sleep=fake_sleep,  # injectable! the same trick as in the exercises
        reraise=True,  # raise the real exception at the end, not tenacity.RetryError
    ):
        with attempt:
            result = await api()
    print(f"  result: {result} after {api.calls} calls; it would have waited {waits} seconds")

    step("4. A permanent error is NOT retried (retrying a 400 just wastes quota)")
    api = Flaky(400)
    try:
        async for attempt in AsyncRetrying(
            stop=stop_after_attempt(5),
            retry=retry_if_exception(worth_retrying),
            sleep=fake_sleep,
            reraise=True,
        ):
            with attempt:
                await api()
    except httpx.HTTPStatusError as exc:
        print(f"  gave up at once with {exc}, after {api.calls} call")
    note(
        "Exercise 5 asks you to write this loop by hand (about 15 lines) so you know what it does."
    )


async def demo_retry_after() -> None:
    step("5. A 429 usually says how long to wait. Listen to it.")

    def server(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "7"}, json={"error": "slow down"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(server)) as client:
        response = await client.get("https://api.example.test/v1/things")
    hint = float(response.headers["retry-after"])
    jitter = random.Random(3).random() * 0.5  # what our own backoff would have said
    print(
        f"  server asked for {hint}s; our jitter alone said {jitter:.2f}s; wait max(...) = {max(hint, jitter)}s"
    )
    note("The server knows its own recovery time better than any formula of yours.")


async def amain() -> None:
    await demo_timeouts()
    show_schedule()
    await demo_tenacity()
    await demo_retry_after()


def main() -> None:
    header("Lesson 4 - timeouts, backoff, jitter, tenacity")
    asyncio.run(amain())


if __name__ == "__main__":
    run(main)
