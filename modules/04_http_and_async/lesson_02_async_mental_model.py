"""Lesson 2 -- the async mental model, for someone who already knows JavaScript promises.

    uv run python modules/04_http_and_async/lesson_02_async_mental_model.py

The timings are real (tiny: 0.1 s per "request") so you can SEE concurrency, not just read about it.
"""

from __future__ import annotations

import asyncio
import time

from academy.runner import header, note, run, step

DELAY = 0.1  # pretend every API call takes 100 ms


async def fetch(name: str) -> str:
    """Stands in for `await client.get(...)`: starts, waits on "the network", finishes."""
    print(f"    start {name}")
    await asyncio.sleep(DELAY)  # <- the await: "I'm waiting; run someone else meanwhile"
    print(f"    end   {name}")
    return name.upper()


async def demo_lazy() -> None:
    step("1. Calling an async function does NOT run it (JavaScript runs it immediately)")
    coroutine = fetch("a")
    print("  type of fetch('a'):", type(coroutine).__name__, " <- nothing has printed yet")
    print("  now we await it:")
    await coroutine
    note(
        "JS: calling an async function starts it and gives you a Promise. Python: it gives you a "
        "recipe (a coroutine) that only runs when awaited or wrapped in a Task."
    )


async def timed(label: str, awaitable) -> None:
    started = time.perf_counter()
    result = await awaitable
    print(f"  {label}: {result}  in about {time.perf_counter() - started:.1f}s")


async def demo_sequential_vs_gather() -> None:
    step("2. Three calls, one after another")
    await timed("sequential", _sequential())
    step("3. Three calls with gather (JS: Promise.all). Note: all start before any ends")
    await timed("gather    ", asyncio.gather(fetch("a"), fetch("b"), fetch("c")))
    note("Total time is the SLOWEST call, not the sum. That is the whole point of async I/O.")


async def _sequential() -> list[str]:
    return [await fetch("a"), await fetch("b"), await fetch("c")]


async def demo_tasks() -> None:
    step("4. create_task: start something now, collect it later")
    task = asyncio.create_task(fetch("background"))
    print("  task created. It has NOT started: the loop only switches tasks at an await.")
    await asyncio.sleep(0)  # give the loop one turn
    print("  ...we yielded for a moment, so now it has started. Do other work here...")
    print("  result:", await task)
    note(
        "Keep a reference to every Task you create: the loop holds only a weak one, so an "
        "unreferenced task can be garbage-collected mid-flight."
    )


async def demo_blocking() -> None:
    step("5. The cardinal sin: a blocking call freezes EVERY task")
    ticks = 0

    async def heartbeat() -> None:
        nonlocal ticks
        while True:
            await asyncio.sleep(0.01)
            ticks += 1

    beat = asyncio.create_task(heartbeat())
    await asyncio.sleep(0.1)
    print(f"  async sleep for 0.1s : heartbeat ticked {ticks} times")
    ticks = 0
    time.sleep(0.09)  # BAD: holds the one thread; the loop cannot run anything else
    print(f"  time.sleep for 0.09s : heartbeat ticked {ticks} times  <- it was frozen")
    beat.cancel()
    note(
        "Never call time.sleep, requests.get or a slow CPU loop inside async code. Use the async "
        "equivalent (asyncio.sleep, httpx.AsyncClient) or push it to a thread: asyncio.to_thread()."
    )


async def amain() -> None:
    await demo_lazy()
    await demo_sequential_vs_gather()
    await demo_tasks()
    await demo_blocking()


def main() -> None:
    header(
        "Lesson 2 - the async mental model", "One thread, one event loop, many tasks taking turns."
    )
    asyncio.run(amain())  # JS has a loop already running; in Python you start one explicitly


if __name__ == "__main__":
    run(main)
