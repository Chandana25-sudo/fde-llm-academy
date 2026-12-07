"""Tests for module 04. Run:  uv run academy test 4

No network and no real waiting. Two tricks make that possible, and both are worth stealing:

* HTTP: ``httpx.MockTransport(handler)`` -- a real httpx client whose "network" is a Python function.
* Time: the code under test takes ``sleep`` / ``clock`` / ``rng`` arguments, and ``FakeTime`` below
  records the sleeps instead of performing them. A retry schedule becomes a plain list you can
  assert on.

pytest-asyncio runs in "auto" mode (see pyproject.toml), so an async test is just ``async def``.
"""

from __future__ import annotations

import asyncio

import httpx
import pytest


# ------------------------------------------------------------------------------ helpers ----
class FakeTime:
    """A clock you steer by hand. ``sleep`` records the request and (optionally) moves ``now``."""

    def __init__(self, *, advance: bool = True) -> None:
        self.now = 0.0
        self.sleeps: list[float] = []
        self.advance = advance

    def clock(self) -> float:
        return self.now

    async def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        if self.advance:
            self.now += seconds
        await asyncio.sleep(0)  # like a real sleep, hand control back to the event loop


class Probe:
    """Counts how many pieces of work are inside ``work()`` at once (the peak is the point)."""

    def __init__(self) -> None:
        self.current = 0
        self.peak = 0

    async def work(self, ticks: int = 3) -> None:
        self.current += 1
        self.peak = max(self.peak, self.current)
        try:
            for _ in range(ticks):
                await asyncio.sleep(0)  # yield to the event loop, like waiting on the network
        finally:
            self.current -= 1


def json_ok(body):
    return httpx.Response(200, json=body)


def sync_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler), base_url="https://api.example.test")


def async_client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        transport=httpx.MockTransport(handler), base_url="https://api.example.test"
    )


# ---------------------------------------------------------------------------- exercise 1 ----
def test_get_json_returns_the_parsed_body(ex):
    with sync_client(lambda request: json_ok({"id": 7, "name": "Acme"})) as client:
        assert ex.get_json(client, "/customers/7") == {"id": 7, "name": "Acme"}


def test_get_json_passes_params_to_httpx(ex):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["query"] = dict(request.url.params)
        return json_ok([])

    with sync_client(handler) as client:
        ex.get_json(client, "/customers", params={"page": 2, "q": "a&b"})
    assert seen["query"] == {"page": "2", "q": "a&b"}, "let httpx build (and escape) the query"


@pytest.mark.parametrize("status", [400, 401, 404, 429, 500, 503])
def test_get_json_raises_http_failure_for_non_2xx(ex, status):
    def handler(request):
        return httpx.Response(status, json={"error": "nope"})

    with sync_client(handler) as client, pytest.raises(ex.HttpFailure) as info:
        ex.get_json(client, "/thing")
    assert info.value.status == status
    assert "/thing" in info.value.url


@pytest.mark.parametrize(
    ("header", "expected"),
    [("7", 7.0), ("0.5", 0.5), ("Wed, 21 Oct 2026 07:28:00 GMT", None), (None, None)],
)
def test_get_json_reads_retry_after_seconds(ex, header, expected):
    headers = {"Retry-After": header} if header is not None else {}

    def handler(request):
        return httpx.Response(429, headers=headers, json={})

    with sync_client(handler) as client, pytest.raises(ex.HttpFailure) as info:
        ex.get_json(client, "/x")
    assert info.value.retry_after == expected


def test_get_json_lets_network_errors_propagate(ex):
    def handler(request):
        raise httpx.ConnectError("connection refused", request=request)

    with sync_client(handler) as client, pytest.raises(httpx.ConnectError):
        ex.get_json(client, "/x")


# ---------------------------------------------------------------------------- exercise 2 ----
async def test_aget_json_returns_the_parsed_body(ex):
    async with async_client(lambda request: json_ok({"ok": True})) as client:
        result = await ex.aget_json(client, "/ping")
    assert result == {"ok": True}, "did you forget an `await`? that would hand back a coroutine"


async def test_aget_json_passes_params(ex):
    seen = {}

    def handler(request):
        seen.update(request.url.params)
        return json_ok({})

    async with async_client(handler) as client:
        await ex.aget_json(client, "/search", params={"q": "invoice"})
    assert seen == {"q": "invoice"}


async def test_aget_json_raises_http_failure_with_retry_after(ex):
    def handler(request):
        return httpx.Response(429, headers={"retry-after": "3"}, json={})

    async with async_client(handler) as client:
        with pytest.raises(ex.HttpFailure) as info:
            await ex.aget_json(client, "/busy")
    assert info.value.status == 429
    assert info.value.retry_after == 3.0


# ---------------------------------------------------------------------------- exercise 3 ----
async def test_gather_limited_keeps_input_order_even_when_finish_order_differs(ex):
    n = 6

    def make(i):
        async def job():
            for _ in range(n - i):  # item 0 is the slowest, item 5 the fastest
                await asyncio.sleep(0)
            return i

        return job

    result = await ex.gather_limited([make(i) for i in range(n)], limit=n)
    assert result == list(range(n)), "results must line up with the inputs, not finish order"


async def test_gather_limited_never_exceeds_the_limit(ex):
    probe = Probe()

    async def job():
        await probe.work()

    await ex.gather_limited([job] * 10, limit=3)
    assert probe.peak == 3, f"peak concurrency was {probe.peak}; expected exactly the limit, 3"


async def test_gather_limited_with_limit_one_is_sequential(ex):
    events: list[str] = []

    def make(i):
        async def job():
            events.append(f"start {i}")
            await asyncio.sleep(0)
            events.append(f"end {i}")
            return i

        return job

    await ex.gather_limited([make(i) for i in range(3)], limit=1)
    assert events == ["start 0", "end 0", "start 1", "end 1", "start 2", "end 2"]


async def test_gather_limited_edge_cases(ex):
    assert await ex.gather_limited([], limit=3) == []

    async def one():
        return "x"

    assert await ex.gather_limited([one], limit=50) == ["x"]
    with pytest.raises(ValueError):
        await ex.gather_limited([one], limit=0)


async def test_gather_limited_propagates_a_failure(ex):
    async def ok():
        return 1

    async def boom():
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError, match="boom"):
        await ex.gather_limited([ok, boom, ok], limit=2)


# ---------------------------------------------------------------------------- exercise 4 ----
def doc_handler(probe: Probe | None = None, *, fail=None):
    """MockTransport handler for /docs/<n>. Later documents answer faster than earlier ones."""
    fail = fail or {}

    async def handler(request: httpx.Request) -> httpx.Response:
        n = int(request.url.path.rsplit("/", 1)[1])
        if probe is not None:
            await probe.work(ticks=8 - n)
        if n in fail:
            action = fail[n]
            if isinstance(action, Exception):
                raise action
            return httpx.Response(action, json={"error": "x"})
        return json_ok({"doc": n})

    return handler


async def test_fetch_all_preserves_input_order(ex):
    urls = [f"/docs/{n}" for n in range(1, 7)]
    async with async_client(doc_handler(Probe())) as client:
        results = await ex.fetch_all(client, urls, limit=6)
    assert [r.value for r in results] == [{"doc": n} for n in range(1, 7)]
    assert all(r.ok for r in results)


async def test_fetch_all_respects_the_concurrency_limit(ex):
    probe = Probe()
    urls = [f"/docs/{n}" for n in range(1, 7)] * 2
    async with async_client(doc_handler(probe)) as client:
        results = await ex.fetch_all(client, urls, limit=2)
    assert len(results) == 12
    assert probe.peak == 2, f"{probe.peak} requests were in flight at once; the limit was 2"


async def test_fetch_all_turns_failures_into_settled_errors(ex):
    urls = [f"/docs/{n}" for n in range(1, 5)]
    handler = doc_handler(fail={2: 503, 3: httpx.ConnectError("refused")})
    async with async_client(handler) as client:
        results = await ex.fetch_all(client, urls, limit=4)
    assert [r.ok for r in results] == [True, False, False, True]
    assert isinstance(results[1].error, ex.HttpFailure) and results[1].error.status == 503
    assert isinstance(results[2].error, httpx.ConnectError)
    assert results[3].value == {"doc": 4}, "a failure in the middle must not lose later results"


async def test_fetch_all_does_not_hide_bugs(ex):
    handler = doc_handler(fail={1: KeyError("a bug in OUR code")})
    async with async_client(handler) as client:
        with pytest.raises(KeyError):
            await ex.fetch_all(client, ["/docs/1"], limit=1)


async def test_fetch_all_with_no_urls(ex):
    async with async_client(doc_handler()) as client:
        assert await ex.fetch_all(client, []) == []


# ---------------------------------------------------------------------------- exercise 5 ----
def flaky(*outcomes):
    """An async fn that plays back ``outcomes`` in order: exceptions are raised, the rest returned."""
    script = list(outcomes)
    calls: list[int] = []

    async def fn():
        calls.append(1)
        item = script.pop(0)
        if isinstance(item, BaseException):
            raise item
        return item

    fn.calls = calls  # type: ignore[attr-defined]
    return fn


async def test_retry_returns_immediately_on_success(ex):
    time = FakeTime()
    fn = flaky("fine")
    assert await ex.retry_async(fn, sleep=time.sleep, rng=lambda: 1.0) == "fine"
    assert len(fn.calls) == 1
    assert time.sleeps == []


async def test_retry_backs_off_exponentially(ex):
    time = FakeTime()
    fn = flaky(TimeoutError(), TimeoutError(), TimeoutError(), "finally")
    result = await ex.retry_async(fn, attempts=4, base_delay=0.5, sleep=time.sleep, rng=lambda: 1.0)
    assert result == "finally"
    assert time.sleeps == [0.5, 1.0, 2.0], "wait ceiling doubles each time: 0.5, 1, 2"


async def test_retry_applies_full_jitter(ex):
    time = FakeTime()
    fn = flaky(TimeoutError(), TimeoutError(), TimeoutError(), "ok")
    await ex.retry_async(fn, attempts=4, base_delay=0.5, sleep=time.sleep, rng=lambda: 0.5)
    assert time.sleeps == [0.25, 0.5, 1.0], "wait = rng() * ceiling"


async def test_retry_calls_rng_once_per_wait(ex):
    time = FakeTime()
    draws = iter([0.1, 0.9, 0.5])  # a 4th draw would raise StopIteration
    fn = flaky(TimeoutError(), TimeoutError(), TimeoutError(), "ok")
    await ex.retry_async(fn, attempts=4, base_delay=0.5, sleep=time.sleep, rng=lambda: next(draws))
    assert time.sleeps == pytest.approx([0.05, 0.9, 1.0])


async def test_retry_caps_the_delay(ex):
    time = FakeTime()
    fn = flaky(*[TimeoutError()] * 4, "ok")
    await ex.retry_async(
        fn, attempts=5, base_delay=1.0, max_delay=3.0, sleep=time.sleep, rng=lambda: 1.0
    )
    assert time.sleeps == [1.0, 2.0, 3.0, 3.0]


async def test_retry_gives_up_and_raises_the_last_error_unchanged(ex):
    time = FakeTime()
    errors = [TimeoutError("one"), TimeoutError("two"), TimeoutError("three")]
    fn = flaky(*errors)
    with pytest.raises(TimeoutError) as info:
        await ex.retry_async(fn, attempts=3, sleep=time.sleep, rng=lambda: 1.0)
    assert info.value is errors[-1], "re-raise the LAST error itself, not a wrapper"
    assert len(fn.calls) == 3
    assert len(time.sleeps) == 2, "no sleep after the final failure -- there is nothing to wait for"


async def test_retry_does_not_retry_permanent_errors(ex):
    time = FakeTime()
    fn = flaky(ValueError("bad input"), "never reached")
    with pytest.raises(ValueError):
        await ex.retry_async(fn, attempts=5, sleep=time.sleep)
    assert len(fn.calls) == 1
    assert time.sleeps == []


async def test_retry_does_not_retry_a_400_but_does_retry_a_503(ex):
    time = FakeTime()
    with pytest.raises(ex.HttpFailure):
        await ex.retry_async(flaky(ex.HttpFailure(400, "/x"), "no"), attempts=3, sleep=time.sleep)
    assert time.sleeps == []
    fn = flaky(ex.HttpFailure(503, "/x"), "yes")
    assert await ex.retry_async(fn, attempts=3, sleep=time.sleep, rng=lambda: 1.0) == "yes"
    assert len(time.sleeps) == 1


async def test_retry_honours_retry_after(ex):
    time = FakeTime()
    fn = flaky(ex.HttpFailure(429, "/x", retry_after=7.0), "ok")
    await ex.retry_async(fn, attempts=2, base_delay=0.5, sleep=time.sleep, rng=lambda: 0.0)
    assert time.sleeps == [7.0], "the server said wait 7s; our own jitter said 0s -- take the max"

    time2 = FakeTime()
    fn2 = flaky(ex.HttpFailure(429, "/x", retry_after=0.1), "ok")
    await ex.retry_async(fn2, attempts=2, base_delay=0.5, sleep=time2.sleep, rng=lambda: 1.0)
    assert time2.sleeps == [0.5]


async def test_retry_accepts_a_custom_predicate(ex):
    time = FakeTime()
    fn = flaky(KeyError("transient here"), "ok")
    result = await ex.retry_async(
        fn, retry_if=lambda exc: isinstance(exc, KeyError), sleep=time.sleep, rng=lambda: 1.0
    )
    assert result == "ok"


async def test_retry_attempts_of_one_means_no_retry(ex):
    time = FakeTime()
    with pytest.raises(TimeoutError):
        await ex.retry_async(flaky(TimeoutError(), "x"), attempts=1, sleep=time.sleep)
    assert time.sleeps == []
    with pytest.raises(ValueError):
        await ex.retry_async(flaky("x"), attempts=0, sleep=time.sleep)


async def test_retry_lets_cancellation_through(ex):
    time = FakeTime()
    fn = flaky(asyncio.CancelledError(), "never")
    with pytest.raises(asyncio.CancelledError):
        await ex.retry_async(fn, attempts=5, retry_if=lambda exc: True, sleep=time.sleep)
    assert len(fn.calls) == 1 and time.sleeps == []


async def test_retry_around_a_real_http_call(ex):
    """The pieces fit: aget_json raises HttpFailure, retry_async retries it, MockTransport scripts it."""
    time = FakeTime()
    statuses = iter([503, 429, 200])

    def handler(request):
        status = next(statuses)
        if status == 200:
            return json_ok({"hello": "world"})
        return httpx.Response(status, headers={"retry-after": "2"}, json={})

    async with async_client(handler) as client:
        result = await ex.retry_async(
            lambda: ex.aget_json(client, "/flaky"), attempts=4, sleep=time.sleep, rng=lambda: 0.0
        )
    assert result == {"hello": "world"}
    assert time.sleeps == [2.0, 2.0]


# ---------------------------------------------------------------------------- exercise 6 ----
async def guarded(awaitable, seconds: float = 2.0):
    """Safety net: if your with_timeout never gives up, fail after 2s instead of hanging forever."""
    task = asyncio.ensure_future(awaitable)
    done, _ = await asyncio.wait({task}, timeout=seconds)
    if not done:
        task.cancel()
        pytest.fail("with_timeout never gave up on work that never finishes")
    return task.result()  # re-raises whatever the awaitable raised


async def test_with_timeout_returns_the_value_when_fast_enough(ex):
    async def quick():
        return 42

    assert await guarded(ex.with_timeout(quick, 5)) == 42


async def test_with_timeout_raises_operation_timeout(ex):
    async def never():
        await asyncio.Event().wait()  # waits forever

    with pytest.raises(ex.OperationTimeout, match=r"timed out after 0\.01s"):
        await guarded(ex.with_timeout(never, 0.01))


async def test_with_timeout_cancels_the_work_so_cleanup_runs(ex):
    cleaned = []

    async def never():
        try:
            await asyncio.Event().wait()
        finally:
            cleaned.append("closed the connection")

    with pytest.raises(ex.OperationTimeout):
        await guarded(ex.with_timeout(never, 0.01))
    assert cleaned == ["closed the connection"], "a timeout must CANCEL the work, not abandon it"


async def test_with_timeout_does_not_swallow_the_work_errors(ex):
    async def broken():
        raise ValueError("bad data")

    with pytest.raises(ValueError, match="bad data"):
        await guarded(ex.with_timeout(broken, 5))


async def test_with_timeout_leaves_a_foreign_timeout_error_alone(ex):
    async def lower_layer_timed_out():
        raise TimeoutError("the proxy timed out")

    with pytest.raises(TimeoutError, match="the proxy timed out"):
        await guarded(ex.with_timeout(lower_layer_timed_out, 5))


# ---------------------------------------------------------------------------- exercise 7 ----
async def test_rate_limiter_lets_the_first_caller_straight_through(ex):
    time = FakeTime()
    limiter = ex.RateLimiter(2, clock=time.clock, sleep=time.sleep)
    await limiter.acquire()
    assert time.sleeps == []


async def test_rate_limiter_spaces_sequential_calls(ex):
    time = FakeTime()
    limiter = ex.RateLimiter(2, clock=time.clock, sleep=time.sleep)  # 2 per second = every 0.5s
    for _ in range(3):
        await limiter.acquire()
    assert time.sleeps == [0.5, 0.5]
    assert time.now == 1.0


async def test_rate_limiter_gives_simultaneous_callers_different_slots(ex):
    time = FakeTime(advance=False)  # sleeps are recorded, not performed: all callers arrive at t=0
    limiter = ex.RateLimiter(2, clock=time.clock, sleep=time.sleep)
    await asyncio.gather(*(limiter.acquire() for _ in range(4)))
    assert sorted(time.sleeps) == [0.5, 1.0, 1.5], (
        "four callers at once must get slots 0, 0.5, 1.0 and 1.5 seconds away -- reserve the slot "
        "BEFORE the first await, or they all pick the same one"
    )


async def test_rate_limiter_does_not_bank_idle_time(ex):
    time = FakeTime()
    limiter = ex.RateLimiter(2, clock=time.clock, sleep=time.sleep)
    await limiter.acquire()  # t=0
    time.now = 100.0  # a long quiet period...
    await limiter.acquire()  # ...so this one goes at once
    assert time.sleeps == []
    await (
        limiter.acquire()
    )  # but there is no "saved up" burst: this one still waits a full interval
    assert time.sleeps == [0.5]


async def test_rate_limiter_interval_follows_the_rate(ex):
    time = FakeTime()
    limiter = ex.RateLimiter(4, clock=time.clock, sleep=time.sleep)
    await limiter.acquire()
    await limiter.acquire()
    assert time.sleeps == [0.25]


# ---------------------------------------------------------------------------- exercise 8 ----
class CountingLimiter:
    """Stands in for RateLimiter: records when acquire() happens relative to the work."""

    def __init__(self, events: list[str] | None = None) -> None:
        self.events = events if events is not None else []

    async def acquire(self) -> None:
        self.events.append("acquire")


async def test_batch_map_returns_outcomes_in_input_order(ex):
    async def double(x):
        for _ in range(10 - x):  # later items finish first
            await asyncio.sleep(0)
        return x * 2

    results = await ex.batch_map(list(range(1, 8)), double, concurrency=7)
    assert [r.value for r in results] == [2, 4, 6, 8, 10, 12, 14]
    assert all(r.ok for r in results)


async def test_batch_map_captures_failures_and_keeps_going(ex):
    async def fn(x):
        if x == 3:
            raise ValueError(f"cannot handle {x}")
        return x

    results = await ex.batch_map([1, 2, 3, 4], fn)
    assert [r.ok for r in results] == [True, True, False, True]
    assert isinstance(results[2].error, ValueError)
    assert results[3].value == 4


async def test_batch_map_does_not_retry_by_default(ex):
    time = FakeTime()
    calls = []

    async def fn(x):
        calls.append(x)
        raise ex.HttpFailure(503, "/x")

    results = await ex.batch_map(["a"], fn, sleep=time.sleep)
    assert not results[0].ok
    assert calls == ["a"], "attempts defaults to 1: no retries"
    assert time.sleeps == []


async def test_batch_map_retries_transient_failures(ex):
    time = FakeTime()
    seen: dict[str, int] = {}

    async def fn(x):
        seen[x] = seen.get(x, 0) + 1
        if x == "flaky" and seen[x] < 3:
            raise ex.HttpFailure(429, "/x")
        return x.upper()

    results = await ex.batch_map(
        ["steady", "flaky"], fn, attempts=3, sleep=time.sleep, rng=lambda: 1.0
    )
    assert [r.value for r in results] == ["STEADY", "FLAKY"]
    assert seen == {"steady": 1, "flaky": 3}
    assert sorted(time.sleeps) == [0.5, 1.0]


async def test_batch_map_does_not_retry_permanent_errors(ex):
    time = FakeTime()
    calls = []

    async def fn(x):
        calls.append(x)
        raise ValueError("bad document")

    results = await ex.batch_map(["a"], fn, attempts=5, sleep=time.sleep)
    assert not results[0].ok
    assert calls == ["a"]


async def test_batch_map_respects_the_concurrency_limit(ex):
    probe = Probe()

    async def fn(x):
        await probe.work()
        return x

    results = await ex.batch_map(list(range(9)), fn, concurrency=3)
    assert len(results) == 9
    assert probe.peak == 3, f"peak concurrency was {probe.peak}; expected 3"


async def test_batch_map_asks_the_limiter_before_every_attempt(ex):
    time = FakeTime()
    events: list[str] = []
    limiter = CountingLimiter(events)
    failures = {"left": 1}

    async def fn(x):
        events.append(f"call {x}")
        if failures["left"]:
            failures["left"] -= 1
            raise ex.HttpFailure(503, "/x")
        return x

    await ex.batch_map(
        ["a"], fn, limiter=limiter, attempts=2, sleep=time.sleep, rng=lambda: 0.0, concurrency=1
    )
    assert events == ["acquire", "call a", "acquire", "call a"], (
        "acquire() must run before EVERY attempt -- a retry is another request against the quota"
    )


async def test_batch_map_with_a_real_rate_limiter(ex):
    time = FakeTime(advance=False)
    limiter = ex.RateLimiter(2, clock=time.clock, sleep=time.sleep)

    async def fn(x):
        return x

    results = await ex.batch_map(list(range(5)), fn, concurrency=5, limiter=limiter)
    assert [r.value for r in results] == [0, 1, 2, 3, 4]
    assert sorted(time.sleeps) == [0.5, 1.0, 1.5, 2.0]


async def test_batch_map_reports_progress(ex):
    done: list[tuple[int, bool]] = []

    async def fn(x):
        if x == 2:
            raise ValueError("bad")
        return x

    await ex.batch_map([0, 1, 2], fn, on_done=lambda i, settled: done.append((i, settled.ok)))
    assert sorted(done) == [(0, True), (1, True), (2, False)]


async def test_batch_map_with_no_items(ex):
    async def fn(x):
        return x

    assert await ex.batch_map([], fn) == []
