"""Lesson 3 -- parallel tool calls, and what to do when a tool fails.

    uv run python modules/09_tool_use_and_agents/lesson_03_parallel_and_errors.py

One reply can ask for SEVERAL tools. You answer ALL of them in ONE user message. A tool that
fails is not a crash: you send ``is_error: true`` and Claude adapts.
"""

from concurrent.futures import ThreadPoolExecutor
from typing import Any

from academy import config
from academy.fakes import text_message, tool_use_message
from academy.llm import text_of
from academy.runner import header, lesson_client, note, run, show, step

ORDERS = {"A-1001": "shipped, arrives Thursday"}
TOOLS = [
    {
        "name": "get_order",
        "description": "Look up one order by id and return its status.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string", "description": "e.g. A-1001"}},
            "required": ["order_id"],
        },
    }
]

CANNED = [
    tool_use_message(
        ("get_order", {"order_id": "A-1001"}),
        ("get_order", {"order_id": "A-9999"}),
        text="I'll check both orders at once.",
    ),
    text_message(
        "A-1001 is shipped (arrives Thursday). I could not find A-9999 -- could you check the number?"
    ),
]


def run_one(block) -> dict:
    """One tool_use block in, one tool_result out. Failures become is_error results."""
    try:
        return {
            "type": "tool_result",
            "tool_use_id": block.id,
            "content": ORDERS[block.input["order_id"]],
        }
    except KeyError as exc:
        return {
            "type": "tool_result",
            "tool_use_id": block.id,
            "is_error": True,
            "content": f"No order with id {exc}. Ask the customer to double-check the number.",
        }


def main() -> None:
    header("Lesson 3 - Parallel calls and tool errors")
    client = lesson_client(CANNED)
    messages: list[dict[str, Any]] = [
        {"role": "user", "content": "What is the status of A-1001 and A-9999?"}
    ]

    step("Claude asks for TWO tools in one reply")
    reply = client.messages.create(
        model=config.MODEL, max_tokens=2048, tools=TOOLS, messages=messages
    )
    calls = [b for b in reply.content if b.type == "tool_use"]
    print("tool_use blocks:", [(b.name, b.input) for b in calls])
    messages.append({"role": "assistant", "content": reply.content})

    step("Run them (independent reads can run at the same time; map() keeps the ORDER)")
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(run_one, calls))
    show("results", results)
    note("Each result carries the tool_use_id of the call it answers. The second one is_error.")

    step("Send them back the RIGHT way: one user message, every result")
    messages.append({"role": "user", "content": results})
    print("roles so far:", [m["role"] for m in messages])
    wrong = [{"role": "user", "content": [r]} for r in results]
    print(
        "the WRONG way would be", len(wrong), "separate user messages:", [m["role"] for m in wrong]
    )
    note("Splitting results across messages works against the API's grain: Claude learns from the")
    note(
        "history you show it, and stops asking for parallel calls. Always one message, all results."
    )

    step("Claude reads the error and recovers (it does not crash, and neither do you)")
    final = client.messages.create(
        model=config.MODEL, max_tokens=2048, tools=TOOLS, messages=messages
    )
    print("FINAL:", text_of(final))
    note("A good error message is an instruction: say what went wrong AND what to try next.")


if __name__ == "__main__":
    run(main)
