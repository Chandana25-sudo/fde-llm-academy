"""Lesson 4 -- observability: one structured log line per model call, and what you can ask of them.

    uv run python modules/12_production_llm/lesson_04_observability.py

Rule of thumb: if a question about cost or quality needs a new deploy to answer, you logged too
little. If a log line contains a customer's raw text, you logged too much.
"""

import contextlib
import contextvars
import hashlib
import json
import re

import anthropic

from academy import config
from academy.fakes import FakeAnthropic, api_error, text_message
from academy.runner import console, header, note, run, step

PRICE_IN, PRICE_OUT = 2.0, 10.0  # Sonnet, $ per million tokens
trace_id: contextvars.ContextVar[str] = contextvars.ContextVar("trace_id", default="-")


class Clock:
    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


clock = Clock()
DEPTH = [0]  # how many spans are open right now (demo only)
LOG: list[dict] = []  # in production: logging.getLogger(...).info(json.dumps(record))


def redact(text: str) -> str:
    text = re.sub(r"sk-ant-[\w-]{8,}", "[API_KEY]", text)
    return re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[EMAIL]", text)


def observed_call(client, *, feature: str, customer: str, prompt_version: str, **request):
    """Make a call and write exactly one JSON log line about it -- success or failure."""
    start = clock()
    record = {
        "event": "llm_call", "trace_id": trace_id.get(), "feature": feature,
        "customer": hashlib.sha256(customer.encode()).hexdigest()[:8],  # pseudonymised
        "model": request["model"], "prompt_version": prompt_version,
    }  # fmt: skip
    try:
        reply = client.messages.create(**request)
    except anthropic.APIError as exc:
        record |= {"outcome": "error", "error_type": type(exc).__name__,
                   "status": getattr(exc, "status_code", None), "request_id": getattr(exc, "request_id", None)}  # fmt: skip
        raise
    else:
        u = reply.usage
        cost = (u.input_tokens * PRICE_IN + u.output_tokens * PRICE_OUT) / 1e6
        record |= {"outcome": "ok", "request_id": getattr(reply, "_request_id", None),
                   "stop_reason": reply.stop_reason, "input_tokens": u.input_tokens,
                   "output_tokens": u.output_tokens, "cost_usd": round(cost, 6)}  # fmt: skip
        return reply
    finally:
        LOG.append(record | {"latency_ms": round((clock() - start) * 1000)})


def slow(seconds: float, reply):
    """A scripted reply that 'takes' ``seconds`` on our fake clock."""

    def respond(_request):
        clock.now += seconds
        if isinstance(reply, BaseException):
            raise reply
        return reply

    return respond


@contextlib.contextmanager
def span(name: str):
    t0 = clock()
    DEPTH[0] += 1
    try:
        yield
    finally:
        DEPTH[0] -= 1
        console.print(f"  {'  ' * DEPTH[0]}span {name:<14} {(clock() - t0) * 1000:>6.0f} ms")


def main() -> None:
    header("Lesson 4 - Observability", "Structured logs, metrics derived from them, and a trace.")
    ask = {
        "model": config.SONNET,
        "max_tokens": 256,
        "messages": [{"role": "user", "content": "hi"}],
    }
    client = FakeAnthropic([
        slow(1.8, text_message("Refund approved.", input_tokens=412, output_tokens=96)),
        slow(0.2, api_error(429, "rate limited")),
        slow(2.6, text_message("Cut o", stop_reason="max_tokens", input_tokens=500, output_tokens=256)),
        slow(1.1, text_message("ok", input_tokens=300, output_tokens=40)),
    ])  # fmt: skip

    step("1. Four calls through one wrapper -> four JSON lines (never the prompt itself)")
    trace_id.set("trace-9f2c")
    for _ in range(4):
        with contextlib.suppress(anthropic.APIError):
            observed_call(client, feature="triage", customer="acme-eu", prompt_version="v14", **ask)
    console.print_json(json.dumps(LOG[0]))
    note(
        "Pseudonymise customer ids, keep the request_id, and put tokens AND dollars on every line."
    )

    step("2. Redact before anything free-text reaches a log")
    raw = "Customer ada@acme.example pasted key sk-ant-api03-ABCDEFGH1234 into the chat"
    console.print(f"  raw     : {raw}")
    console.print(f"  logged  : {redact(raw)}")
    note(
        "Exercise 6 builds a stronger redact_pii. Regexes are a floor: names and addresses slip through."
    )

    step("3. Dashboards are queries over those lines")
    ok = [r for r in LOG if r["outcome"] == "ok"]
    latencies = sorted(r["latency_ms"] for r in LOG)
    console.print(f"  calls={len(LOG)}  error_rate={1 - len(ok) / len(LOG):.0%}  "
                  f"p50={latencies[len(latencies) // 2]}ms  max={latencies[-1]}ms  "
                  f"cost=${sum(r['cost_usd'] for r in ok):.4f}")  # fmt: skip
    truncated = [r for r in ok if r["stop_reason"] == "max_tokens"]
    console.print(
        f"  stop_reason=max_tokens on {len(truncated)} of {len(ok)} answers  <- an alert, not a shrug"
    )

    step("4. Tracing in one idea: a span is a named, timed block; spans nest")
    with span("handle_ticket"):
        clock.now += 0.05
        with span("retrieve_docs"):
            clock.now += 0.30
        with span("llm_call"):
            clock.now += 1.80
    note(
        "OpenTelemetry (the anthropic SDK has an `open_telemetry=` option) gives you this plus export."
    )


if __name__ == "__main__":
    run(main)
