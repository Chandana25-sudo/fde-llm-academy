"""Lesson 3 -- reliability: what the SDK already does, and the three things it does not.

    uv run python modules/12_production_llm/lesson_03_reliability.py

Nothing here sleeps: time is a number we move forward by hand (that is how you test timeouts).
"""

import hashlib
import json

import anthropic

from academy import config
from academy.fakes import FakeAnthropic, api_error, error_response, message_json, mock_api
from academy.llm import text_of
from academy.runner import console, header, note, run, step


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class Breaker:
    """A tiny circuit breaker (exercise 4 asks you to build the full one)."""

    def __init__(self, threshold: int, cooldown: float, clock: Clock) -> None:
        self.threshold, self.cooldown, self.clock = threshold, cooldown, clock
        self.fails, self.opened_at = 0, None

    @property
    def state(self) -> str:
        if self.opened_at is None:
            return "closed"
        return "half_open" if self.clock() - self.opened_at >= self.cooldown else "open"

    def call(self, fn):
        if self.state == "open":
            return "REFUSED (circuit open, API not called)"
        try:
            out = fn()
        except anthropic.APIError:
            self.fails += 1
            if self.state == "half_open" or self.fails >= self.threshold:
                self.opened_at, self.fails = self.clock(), 0
            return "failed"
        self.fails, self.opened_at = 0, None
        return out


def main() -> None:
    header("Lesson 3 - Reliability", "Retries, a circuit breaker, fallbacks, and a polite queue.")
    ask = {
        "model": config.HAIKU,
        "max_tokens": 64,
        "messages": [{"role": "user", "content": "ping"}],
    }

    # ------------------------------------------------------------------------------------ 1
    step("1. The SDK retries 429/5xx/network errors for you (twice, with backoff)")
    api = mock_api(
        error_response(529, "Overloaded", retry_after="0.01"), message_json("pong"), max_retries=2
    )
    reply = api.client.messages.create(**ask)
    console.print(f"  network saw {len(api.requests)} requests; you got: {reply.content[0].text!r}")
    api = mock_api(error_response(529, "Overloaded"), max_retries=0)
    try:
        api.client.messages.create(**ask)
    except anthropic.InternalServerError as exc:
        console.print(f"  with max_retries=0 the 529 reaches you as {type(exc).__name__}")
    tuned = api.client.with_options(timeout=20.0, max_retries=1)
    console.print(f"  per-call tuning: timeout={tuned.timeout} max_retries={tuned.max_retries}")
    note(
        "Worst case wall-clock = timeout x (max_retries + 1). A 10-minute default x 3 is a long hang."
    )

    # ------------------------------------------------------------------------------------ 2
    step("2. A circuit breaker: after repeated failures, stop calling and fail fast")
    clock = Clock()
    breaker = Breaker(threshold=3, cooldown=30, clock=clock)

    def outage():
        raise api_error(529)

    for i in range(1, 4):
        breaker.call(outage)
        console.print(f"  t={clock():>4.0f}s  call {i} failed        -> state {breaker.state}")
    console.print(f"  t={clock():>4.0f}s  call 4 -> {breaker.call(lambda: 'ok')}")
    clock.now = 31
    console.print(f"  t={clock():>4.0f}s  cooldown over            -> state {breaker.state}")
    console.print(
        f"  t={clock():>4.0f}s  probe call -> {breaker.call(lambda: 'ok')!r}  -> state {breaker.state}"
    )
    note(
        "Fast failure is a feature: the user gets an instant 'try later' and the struggling API gets air."
    )

    # ------------------------------------------------------------------------------------ 3
    step("3. Fallback: when the primary is unavailable, answer with something else")
    primary = FakeAnthropic([api_error(529, "Overloaded")])
    backup = FakeAnthropic(["Served by the backup model."])
    for index, (client, model) in enumerate([(primary, config.OPUS), (backup, config.SONNET)]):
        try:
            text = client.messages.create(model=model, max_tokens=64, messages=ask["messages"])
            console.print(f"  target {index} ({model}) answered: {text_of(text)!r}")
            break
        except (anthropic.RateLimitError, anthropic.InternalServerError) as exc:
            console.print(f"  target {index} ({model}) unavailable: {type(exc).__name__} -> next")
    note(
        "Fall back on 429/5xx/network. Never on a 400: your bug would fail identically on every target."
    )

    # ------------------------------------------------------------------------------------ 4
    step("4. A rate-limit-aware queue: plan start times instead of firing them all at once")
    rate, burst = 5.0, 2  # a token bucket: 5 requests/second, bursts of at most 2
    starts = [0.0 if i < burst else round((i - burst + 1) / rate, 2) for i in range(8)]
    console.print(f"  naive: all 8 start at t=0.   planned: start at t = {starts} seconds")
    note(
        "A token bucket (or a semaphore) smooths bursts so you hit the limit rarely, not constantly."
    )

    step("5. Idempotency: a retried tool call must not refund twice")
    done: dict[str, str] = {}

    def refund(order: str, amount: float) -> str:
        key = hashlib.sha256(json.dumps([order, amount], sort_keys=True).encode()).hexdigest()[:12]
        if key in done:
            return f"{done[key]} (replayed, NOT executed again)"
        done[key] = f"refunded ${amount} on {order}"
        return done[key]

    console.print("  ", refund("A-1001", 25.0))
    console.print("  ", refund("A-1001", 25.0))
    note(
        "Derive the key from the request (or have the caller send one) and store it with the result."
    )


if __name__ == "__main__":
    run(main)
