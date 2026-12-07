"""Lesson 5 -- the SDK's tool runner (BETA): the same loop, written for you.

    uv run python modules/09_tool_use_and_agents/lesson_05_sdk_tool_runner.py

``@beta_tool`` turns a typed Python function into a tool (schema from the type hints and the
docstring) and ``client.beta.messages.tool_runner(...)`` runs the loop. This lesson drives the REAL
SDK over a scripted fake network (``mock_api``), so it is offline in every mode.
"""

import inspect
import logging

from anthropic import beta_tool

from academy import config
from academy.fakes import message_json, mock_api, tool_use_json
from academy.runner import header, note, run, show, step


@beta_tool
def lookup_order(order_id: str) -> str:
    """Look up one order and return its status.

    Args:
        order_id: The order id, for example A-1001.
    """
    return f"{order_id}: shipped, arrives Thursday"


@beta_tool
def flaky_tool(order_id: str) -> str:
    """Fetch the carrier record for an order (this one always fails, to show error handling).

    Args:
        order_id: The order id, for example A-1001.
    """
    raise RuntimeError("carrier API timed out")


def runner_for(api, tools, question):
    params = inspect.signature(api.client.beta.messages.tool_runner).parameters
    # SDK 2.x opts into a beta server-side "message thread" by default; thread=False sends the
    # full history each time, exactly like the manual loop. (Older SDKs have no such parameter.)
    extra = {"thread": False} if "thread" in params else {}
    return api.client.beta.messages.tool_runner(
        model=config.MODEL,
        max_tokens=1024,
        max_iterations=5,  # there is NO limit by default: always set one
        tools=tools,
        messages=[{"role": "user", "content": question}],
        **extra,
    )


def main() -> None:
    header(
        "Lesson 5 - The SDK tool runner (beta)",
        "Real SDK, fake network: nothing leaves your laptop.",
    )

    step("The schema comes from the function signature and docstring")
    show("lookup_order.to_dict()", lookup_order.to_dict())

    step("Run the loop: you write the tools, the SDK writes the loop")
    api = mock_api(
        tool_use_json("lookup_order", {"order_id": "A-1001"}),
        message_json("Order A-1001 shipped and arrives Thursday."),
    )
    runner = runner_for(api, [lookup_order], "Where is order A-1001?")
    for message in runner:  # one iteration per model reply
        print("model reply:", message.stop_reason, [b.type for b in message.content])
    print("HTTP requests made:", len(api.requests))
    print("roles in request 2:", [m["role"] for m in api.requests[1]["messages"]])

    step("A tool that raises becomes an is_error result automatically")
    logging.getLogger("anthropic").setLevel(
        logging.CRITICAL
    )  # the SDK logs a traceback; keep output tidy
    api = mock_api(
        tool_use_json("flaky_tool", {"order_id": "A-1001"}),
        message_json("The carrier system is down; please try again later."),
    )
    runner_for(api, [flaky_tool], "Check the carrier record for A-1001.").until_done()
    print("result sent back:", api.requests[1]["messages"][-1]["content"][0])

    note("BETA: names and behaviour can change between SDK releases. Pin your anthropic version.")
    note(
        "Approval gates go INSIDE the tool function here. For richer control, write the manual loop."
    )
    note(
        "Set max_iterations. By default the runner loops until the model stops, however long that takes."
    )


if __name__ == "__main__":
    run(main)
