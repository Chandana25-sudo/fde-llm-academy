"""Animated diagrams for module 04. Build with: uv run python scripts/build_diagrams.py --only 04_http_and_async"""

from academy.diagrams import (
    Actor,
    Chip,
    Chips,
    Flow,
    Go,
    Layer,
    Msg,
    Node,
    Note,
    Row,
    Sequence,
    Stack,
)

DIAGRAMS = [
    Sequence(
        name="m04-event-loop",
        title="One thread, many requests in flight",
        subtitle="await = 'I'm waiting on the network, run someone else meanwhile'.",
        gap=225,
        actors=[
            Actor("loop", "Event loop", "violet", sub="the scheduler"),
            Actor("a", "Task A", "sky", sub="fetch doc 1"),
            Actor("b", "Task B", "sky", sub="fetch doc 2"),
            Actor("net", "Network", "amber", sub="the slow part"),
        ],
        steps=[
            Msg("loop", "a", "run A", "The loop starts task A and runs it until the first await."),
            Msg("a", "net", "GET /doc/1", "A fires its request and awaits the answer."),
            Msg(
                "a",
                "loop",
                "await: parked",
                "await hands control BACK. A is parked; the thread is free.",
                dashed=True,
            ),
            Msg("loop", "b", "run B", "Instead of idling, the loop runs task B right away."),
            Msg(
                "b",
                "net",
                "GET /doc/2",
                "B fires its request. Two requests are now in flight, on ONE thread.",
            ),
            Msg(
                "b",
                "loop",
                "await: parked",
                "B parks too. The loop has nothing to run: it waits for I/O.",
                dashed=True,
            ),
            Msg(
                "net",
                "loop",
                "doc 1 is ready",
                "The network answers A first. The loop marks A as runnable.",
                dashed=True,
            ),
            Msg(
                "loop",
                "a",
                "resume A",
                "A resumes exactly where it paused, as if await had just returned.",
            ),
            Note(
                "a",
                "return the result",
                "A finishes. B will resume the same way when its answer arrives.",
            ),
        ],
    ),
    Chips(
        name="m04-three-strategies",
        title="Six API calls, three strategies",
        subtitle="Each chip is one second of wall-clock time; every call takes one second.",
        rows=[
            Row(
                "one at a time",
                [Chip(f"{t}s: doc{t + 1}", "sky") for t in range(6)],
                "A plain for-loop with await: safe, polite, and 6 seconds. For 1,000 docs: 17 minutes.",
            ),
            Row(
                "gather, no limit",
                [Chip("1s: doc1 doc2 doc3 doc4 doc5 doc6", "amber")],
                "gather() starts all six at once: 1 second, but 6 requests hit the API in the same instant. At 1,000 docs that is a 429 storm.",
            ),
            Row(
                "gather + Semaphore(2)",
                [
                    Chip("1s: doc1 doc2", "green"),
                    Chip("2s: doc3 doc4", "green"),
                    Chip("3s: doc5 doc6", "green"),
                ],
                "Semaphore(2): never more than two in flight, so 3 seconds. You pick the speed the API can bear.",
            ),
        ],
    ),
    Chips(
        name="m04-backoff-schedule",
        title="Retry waits: none, exponential, exponential + jitter",
        subtitle="The same five failed attempts, with three different ways to wait.",
        rows=[
            Row(
                "retry at once",
                [Chip("wait 0s", "rose")] * 5,
                "No wait: every client hammers a struggling server again immediately, which keeps it struggling.",
            ),
            Row(
                "exponential",
                [
                    Chip("wait 1s", "amber"),
                    Chip("wait 2s", "amber"),
                    Chip("wait 4s", "amber"),
                    Chip("wait 8s", "amber"),
                    Chip("wait 16s", "amber"),
                ],
                "Doubling gives the server room to recover. But 1,000 clients that failed together all retry together.",
            ),
            Row(
                "exp + full jitter",
                [
                    Chip("0.6s", "green"),
                    Chip("1.3s", "green"),
                    Chip("0.4s", "green"),
                    Chip("5.2s", "green"),
                    Chip("11.8s", "green"),
                ],
                "Wait a random time between 0 and the ceiling (1, 2, 4, 8, 16). The herd spreads out. This is the default to reach for.",
            ),
        ],
    ),
    Flow(
        name="m04-retry-after",
        title="One 429, handled properly",
        subtitle="Retry only what can succeed, and listen when the server says how long to wait.",
        col_w=250,
        row_h=120,
        nodes=[
            Node("worker", "Your worker", 0, 0, "sky", sub="retry_async"),
            Node("api", "API", 2, 0, "violet", sub="rate limited"),
            Node("timer", "Backoff timer", 1, 1.4, "amber", sub="await sleep(wait)"),
        ],
        steps=[
            Go("worker", "api", "Attempt 1: the worker sends its request.", label="request"),
            Go(
                "api",
                "worker",
                "429 Too Many Requests, with Retry-After: 2. A transient error: worth retrying.",
                label="429",
                dashed=True,
            ),
            Go(
                "worker",
                "timer",
                "Wait max(random jitter, 2 s). The task parks; the other workers keep going.",
                label="sleep",
            ),
            Go(
                "timer",
                "worker",
                "The timer fires and the worker wakes up.",
                label="wake",
                dashed=True,
            ),
            Go(
                "worker",
                "api",
                "Attempt 2: same request, a polite distance later.",
                label="request",
            ),
            Go(
                "api",
                "worker",
                "200 OK. Success, so return the value. (A 400 would never have been retried.)",
                label="200",
                dashed=True,
            ),
        ],
    ),
    Stack(
        name="m04-resilience-stack",
        title="Fan-out over 1,000 documents: the layers you stack",
        subtitle="Each layer solves one failure mode. Together they are the worker you will write.",
        layers=[
            Layer(
                "The job: 1,000 documents in, 1,000 results out",
                "in input order",
                "sky",
                "The goal: every document processed, results lined up with the input.",
            ),
            Layer(
                "batch_map",
                "one bad document never stops the other 999",
                "green",
                "batch_map turns each failure into data, so one bad document cannot abort the run.",
            ),
            Layer(
                "Semaphore",
                "at most N requests in flight",
                "violet",
                "A semaphore caps concurrency, so you never open 1,000 connections at once.",
            ),
            Layer(
                "retry + backoff + jitter",
                "transient errors only, honour Retry-After",
                "rose",
                "Retries with backoff and jitter absorb the 429s and 5xx that still slip through.",
            ),
            Layer(
                "RateLimiter",
                "at most R requests per minute",
                "amber",
                "A rate limiter paces EVERY attempt, retries included, to the API's per-minute quota. Concurrency alone cannot do that.",
            ),
            Layer(
                "timeout",
                "no call may hang forever",
                "teal",
                "A timeout guarantees that one stuck connection cannot stall a worker forever.",
            ),
            Layer(
                "one shared httpx / SDK client",
                "connection pool, reused",
                "slate",
                "At the bottom: ONE shared async client with a connection pool, created once and reused.",
            ),
        ],
    ),
]
