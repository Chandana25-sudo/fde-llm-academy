"""Lesson 3 -- gather, its failure modes, and bounded concurrency with a Semaphore.

    uv run python modules/04_http_and_async/lesson_03_gather_and_semaphore.py

No clocks here: we count and order events instead, so the output is the same on every run.
"""

from __future__ import annotations

import asyncio

from academy.runner import header, note, run, step


async def job(name: str, ticks: int, *, fail: bool = False, log: list[str] | None = None) -> str:
    """`ticks` event-loop turns of pretend work (an `await` = one turn)."""
    try:
        for _ in range(ticks):
            await asyncio.sleep(0)
        if fail:
            raise RuntimeError(f"{name} blew up")
        if log is not None:
            log.append(name)
        return name
    except asyncio.CancelledError:
        print(f"    {name}: cancelled while working")
        raise


async def demo_order() -> None:
    step("1. gather returns results in INPUT order, not completion order")
    finished: list[str] = []
    results = await asyncio.gather(job("slow", 5, log=finished), job("fast", 1, log=finished))
    print("  finished in this order:", finished)
    print("  gather returned       :", results)
    note("Safe to zip() the results with your inputs. Same promise as JS Promise.all.")


async def demo_failures() -> None:
    step("2. One failure: gather() raises, but its siblings keep running (nobody cancels them)")
    finished: list[str] = []
    try:
        await asyncio.gather(job("bad", 1, fail=True), job("sibling", 3, log=finished))
    except RuntimeError as exc:
        print("  gather raised:", exc)
    await asyncio.sleep(0.01)
    print("  ...yet the sibling still finished in the background:", finished)

    step("3. return_exceptions=True: failures become values (JS: Promise.allSettled)")
    results = await asyncio.gather(job("ok", 1), job("bad", 1, fail=True), return_exceptions=True)
    print(" ", results)
    note("For a batch of 1,000 documents this is usually what you want: collect, then triage.")

    step("4. TaskGroup (3.11+): structured concurrency. One failure cancels the siblings")
    try:
        async with asyncio.TaskGroup() as group:
            group.create_task(job("bad", 1, fail=True))
            group.create_task(job("sibling", 5))
    except* RuntimeError as eg:
        print("  caught an ExceptionGroup:", [str(e) for e in eg.exceptions])
    note(
        "Pick on purpose: gather(return_exceptions=True) = collect everything; TaskGroup = all or nothing."
    )


async def demo_semaphore() -> None:
    step("5. Semaphore: at most N at a time (the single most useful async tool for API work)")
    semaphore = asyncio.Semaphore(3)
    in_flight = peak = 0

    async def limited(i: int) -> int:
        nonlocal in_flight, peak
        async with semaphore:  # a slot is taken here and released automatically on exit
            in_flight += 1
            peak = max(peak, in_flight)
            await job(f"job{i}", 3)
            in_flight -= 1
        return i

    results = await asyncio.gather(*(limited(i) for i in range(10)))
    print(f"  10 jobs, Semaphore(3): peak in flight = {peak}, results in order = {results}")
    note("TS: this is what the `p-limit` package does. Python has it built in.")


async def demo_cancel() -> None:
    step("6. Cancellation: task.cancel() raises CancelledError at the task's current await")
    task = asyncio.create_task(job("long-running", 100))
    await asyncio.sleep(0)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        print("  the task ended as cancelled:", task.cancelled())
    note(
        "CancelledError is a BaseException, so `except Exception` does not catch it. Good: "
        "retry loops must never swallow it."
    )


async def amain() -> None:
    await demo_order()
    await demo_failures()
    await demo_semaphore()
    await demo_cancel()


def main() -> None:
    header("Lesson 3 - gather, failures and semaphores")
    asyncio.run(amain())


if __name__ == "__main__":
    run(main)
