"""Lesson 5 -- fan out over 1,000 documents without getting rate limited.

    uv run python modules/04_http_and_async/lesson_05_fan_out_1000_documents.py

The REAL async Anthropic SDK client talks to a pretend server (``httpx2.MockTransport``) that
answers 429 whenever too many requests are in flight at once -- like a real API protecting
itself. So this runs the same with or without credentials, and it never touches the network.

Three runs over the same 1,000 documents: unbounded gather, a Semaphore, a Semaphore + retries.
Time is squeezed by TIME_SCALE (1 pretend second = 2 real milliseconds) so the lesson takes a few
seconds instead of minutes. The *shape* of what happens is the same.
"""

from __future__ import annotations

import asyncio
import math
import random
from dataclasses import dataclass

import anthropic
import httpx2

from academy import config
from academy.fakes import error_response, message_json
from academy.runner import header, note, run, step

DOCS = [f"Document {i}: the quarterly report for Acme region {i % 7}." for i in range(1000)]
SERVER_CAPACITY = 12  # the pretend API rejects request #13 while 12 are already being served
LATENCY = 1.0  # pretend seconds a request takes to serve
TIME_SCALE = 0.002  # real seconds per pretend second
TRANSIENT = (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError)


@dataclass
class Stats:
    sent: int = 0  # requests the server saw
    rejected: int = 0  # 429s it returned
    serving: int = 0  # requests the server is working on right now
    on_wire: int = 0  # requests our code has in flight right now
    peak: int = 0  # the most requests we ever had in flight at once
    backoff_seconds: float = 0.0  # pretend seconds the retries spent waiting


def make_client(stats: Stats) -> anthropic.AsyncAnthropic:
    async def server(request: httpx2.Request) -> httpx2.Response:
        stats.sent += 1
        if stats.serving >= SERVER_CAPACITY:  # a busy API says no, quickly
            stats.rejected += 1
            return error_response(429, "rate limited", retry_after="2")
        stats.serving += 1
        try:
            await asyncio.sleep(LATENCY * TIME_SCALE)  # "processing time"
            return httpx2.Response(200, json=message_json("Summary: all fine."))
        finally:
            stats.serving -= 1

    return anthropic.AsyncAnthropic(
        api_key="sk-ant-test-not-a-real-key",
        base_url="https://api.example.test",  # never contacted
        max_retries=0,  # ONLY so we can see the 429s. In production, leave the SDK's retries on.
        http_client=anthropic.DefaultAsyncHttpxClient(transport=httpx2.MockTransport(server)),
    )


async def summarise(client: anthropic.AsyncAnthropic, stats: Stats, doc: str) -> str:
    stats.on_wire += 1
    stats.peak = max(stats.peak, stats.on_wire)
    try:
        reply = await client.messages.create(
            model=config.MODEL,
            max_tokens=200,
            messages=[{"role": "user", "content": f"Summarise in one line: {doc}"}],
        )
    finally:
        stats.on_wire -= 1
    return "".join(block.text for block in reply.content if block.type == "text")


async def with_retries(fn, stats: Stats, rng: random.Random, attempts: int = 8):
    for n in range(attempts):
        try:
            return await fn()
        except TRANSIENT as exc:
            if n == attempts - 1:
                raise
            wait = rng.random() * min(30.0, 0.5 * 2**n)  # exponential backoff, full jitter
            headers = getattr(getattr(exc, "response", None), "headers", {})
            wait = max(wait, float(headers.get("retry-after", 0)))  # the server's hint wins
            stats.backoff_seconds += wait
            await asyncio.sleep(wait * TIME_SCALE)


async def run_strategy(name: str, concurrency: int | None, retry: bool) -> None:
    stats = Stats()
    client = make_client(stats)
    rng = random.Random(1)
    semaphore = asyncio.Semaphore(concurrency or len(DOCS))  # no limit = a slot for everyone

    async def one(doc: str):
        async def call() -> str:
            return await summarise(client, stats, doc)

        async with semaphore:
            try:
                return await (with_retries(call, stats, rng) if retry else call())
            except anthropic.APIError as exc:
                return exc  # settled, not crashed: one bad document must not stop the rest

    results = await asyncio.gather(*(one(d) for d in DOCS))
    failed = sum(isinstance(r, Exception) for r in results)
    print(
        f"  {name:<28} requests={stats.sent:>5}  429s={stats.rejected:>4}  "
        f"failed docs={failed:>4}  peak in flight={stats.peak:>4}"
    )


async def amain() -> None:
    step("Same 1,000 documents, same fake API (capacity: 12 at once), three strategies")
    await run_strategy("1. gather, no limit", None, retry=False)
    await run_strategy("2. Semaphore(10)", 10, retry=False)
    await run_strategy("3. Semaphore(16) + retries", 16, retry=True)
    note("1: a 429 storm; almost every document is lost. 2: no 429s: we never exceed capacity.")
    note("3: a bit too eager (16 vs 12), but backoff + Retry-After absorb the rejections.")

    step("What does the concurrency limit buy you? time = ceil(docs / limit) x latency")
    latency = 2.0  # seconds per real Claude call (a plausible figure for a short summary)
    for limit in (1, 10, 50):
        total = math.ceil(len(DOCS) / limit) * latency
        print(f"  limit {limit:>2}: {total / 60:>6.1f} minutes")
    note(
        "Pick the highest limit your API plan allows (its requests-per-minute and tokens-per-minute "
        "limits), not a guess; lower it if 429s appear."
    )
    note("For overnight bulk work with nobody waiting, look at the Message Batches API.")


def main() -> None:
    header("Lesson 5 - fan-out over 1,000 documents", "Why 'just use gather' is not an answer.")
    asyncio.run(amain())


if __name__ == "__main__":
    run(main)
