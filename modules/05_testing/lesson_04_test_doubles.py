"""Lesson 4 -- test doubles: make the clock, HTTP and Claude something you can CONTROL.

    uv run python modules/05_testing/lesson_04_test_doubles.py

This lesson always uses fakes, on purpose: that is what a unit test does. It tours four doubles,
cheapest first -- a fake clock, httpx.MockTransport, FakeAnthropic, and `mock_api` (the real
Anthropic SDK over a fake network) -- and ends with monkeypatch, the tool for code you cannot edit.
"""

import time

import httpx
import pytest

from academy.fakes import FakeAnthropic, api_error, error_response, message_json, mock_api
from academy.llm import text_of
from academy.runner import header, note, run, show, step


class FakeClock:
    """Time only moves when you move it."""

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds


class Session:
    """Testable: the clock is a parameter. (The untestable version calls time.time() inline.)"""

    def __init__(self, clock=time.monotonic, max_age: float = 600) -> None:
        self.clock, self.max_age, self.started = clock, max_age, clock()

    def expired(self) -> bool:
        return self.clock() - self.started >= self.max_age


def fetch_status(http: httpx.Client) -> str:
    try:
        response = http.get("/status", headers={"x-trace": "abc"})
    except httpx.ConnectError:
        return "unreachable"
    return "ok" if response.is_success else f"error {response.status_code}"


def main() -> None:
    header("Lesson 4 - Test doubles", "Real world in, fakes out: the function cannot tell.")

    step("1. A fake clock: a 10-minute timeout, tested in microseconds")
    clock = FakeClock()
    session = Session(clock, max_age=600)
    for elapsed in (0, 599, 1):
        clock.advance(elapsed)
        print(f"after {int(clock() - session.started):>3}s -> expired? {session.expired()}")
    note("Never time.sleep() in a test. Pass the clock in; advance it by hand.")

    step("2. httpx.MockTransport: your HTTP code runs for real, the network is a Python function")
    seen: list[httpx.Request] = []
    answers = iter([httpx.Response(200), httpx.Response(503), None])

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        answer = next(answers)
        if answer is None:
            raise httpx.ConnectError("connection refused", request=request)
        return answer

    http = httpx.Client(base_url="https://api.example.test", transport=httpx.MockTransport(handler))
    print([fetch_status(http) for _ in range(3)])
    print("last request:", seen[-1].method, seen[-1].url, "x-trace =", seen[-1].headers["x-trace"])
    note("You can script failures that are hard to cause for real: 503s, resets, timeouts.")

    step("3. FakeAnthropic: a script of replies, and a log of what your code sent")
    claude = FakeAnthropic(["Paris.", api_error(429, "slow down")])
    ask = {"model": "m", "max_tokens": 50, "messages": [{"role": "user", "content": "Capital?"}]}
    print("reply 1:", text_of(claude.messages.create(**ask)))
    try:
        claude.messages.create(**ask)
    except Exception as exc:
        print("reply 2 raised:", type(exc).__name__)
    show("claude.calls[0] (what we sent)", claude.calls[0])
    try:
        claude.messages.create(**ask)
    except AssertionError as exc:
        print("a third call fails loudly:", str(exc)[:60] + "...")
    note("`calls` lets a test assert on the PROMPT. An exhausted script catches runaway loops.")

    step("4. mock_api: the REAL SDK over a scripted network (for 'what really goes on the wire')")
    api = mock_api(message_json("pong"), error_response(401, "invalid x-api-key"))
    print("answer:", text_of(api.client.messages.create(**ask)))
    print("wire body keys:", sorted(api.requests[0]))
    try:
        api.client.messages.create(**ask)
    except Exception as exc:
        print("real SDK raised:", type(exc).__name__)
    note("Use FakeAnthropic for YOUR logic; mock_api when the SDK's own behaviour matters.")

    step("5. monkeypatch: the tool for code you cannot change (prefer injection when you can)")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(time, "time", lambda: 0.0)
        print("inside the context: time.time() =", time.time())
    print("after: time.time() is back to real:", time.time() > 1_000_000)
    note("In a test you just take the `monkeypatch` fixture; the undo is automatic.")


if __name__ == "__main__":
    run(main)
