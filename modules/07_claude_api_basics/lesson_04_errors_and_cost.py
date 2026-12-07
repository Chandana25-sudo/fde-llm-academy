"""Lesson 4 -- what goes wrong (and what the SDK already handles), plus what it costs.

    uv run python modules/07_claude_api_basics/lesson_04_errors_and_cost.py

This lesson uses ``mock_api``: the REAL anthropic SDK client over a scripted fake network. So the
retry behaviour you see is the genuine SDK -- it just never leaves your laptop. (It works the
same whether or not you have API credentials.)
"""

import anthropic

from academy import config
from academy.fakes import error_response, message_json, mock_api
from academy.runner import header, note, run, show, step

REQUEST = {
    "model": config.MODEL,
    "max_tokens": 256,
    "messages": [{"role": "user", "content": "ping"}],
}


def main() -> None:
    header("Lesson 4 - Errors, retries and cost")

    step("A transient failure: the server says 429, the SDK quietly retries, you never notice")
    api = mock_api(
        error_response(429, "slow down", retry_after="0"),
        message_json("pong"),
        max_retries=2,
    )
    reply = api.client.messages.create(**REQUEST)
    print(
        f"requests the network saw: {len(api.requests)}   final answer: {reply.content[0].text!r}"
    )
    note("Two HTTP requests, one answer. That is the built-in retry (default max_retries=2).")

    step("A permanent failure: 400 is YOUR bug, so retrying would be pointless")
    api = mock_api(error_response(400, "messages: field required"), max_retries=2)
    try:
        api.client.messages.create(**REQUEST)
    except anthropic.BadRequestError as exc:
        print(
            f"requests the network saw: {len(api.requests)}   raised: {type(exc).__name__} (status {exc.status_code})"
        )
    note(
        "Only 408/409/429/5xx and network errors are retried. 400/401/403/404 reach your except block."
    )

    step("Reading the money: usage -> dollars")
    usage = reply.usage
    per_million = {"input": 4.0, "output": 20.0}  # Claude Opus 5.5, $ per million tokens
    cost = (
        usage.input_tokens * per_million["input"] + usage.output_tokens * per_million["output"]
    ) / 1e6
    show("usage", usage)
    print(f"this call cost about ${cost:.6f}")
    note(
        "Tiny per call -- but 100k calls/day at 20x this size is a real budget line. Exercise 5 builds cost_usd()."
    )


if __name__ == "__main__":
    run(main)
