"""Lesson 2 -- the agent loop, written by hand. It is ~15 lines and there is no magic in it.

    uv run python modules/09_tool_use_and_agents/lesson_02_agent_loop.py

The loop: call Claude -> if it asks for tools, run them and send ALL the results in ONE user
message -> call again -> stop when ``stop_reason`` is no longer "tool_use".
"""

from typing import Any

from academy import config
from academy.fakes import text_message, tool_use_message
from academy.llm import text_of
from academy.runner import header, lesson_client, note, run, step

ORDERS = {"A-1001": {"status": "shipped", "customer_id": "C-77", "eta": "Thursday"}}
CUSTOMERS = {"C-77": {"name": "Dana Reyes", "company": "Globex"}}

TOOLS = [
    {
        "name": "get_order",
        "description": "Look up one order by id: status, customer_id and delivery estimate.",
        "input_schema": {
            "type": "object",
            "properties": {"order_id": {"type": "string", "description": "e.g. A-1001"}},
            "required": ["order_id"],
        },
    },
    {
        "name": "get_customer",
        "description": "Look up a customer by customer_id (as returned by get_order).",
        "input_schema": {
            "type": "object",
            "properties": {"customer_id": {"type": "string", "description": "e.g. C-77"}},
            "required": ["customer_id"],
        },
    },
]
REGISTRY = {
    "get_order": lambda order_id: str(ORDERS[order_id]),
    "get_customer": lambda customer_id: str(CUSTOMERS[customer_id]),
}

CANNED = [
    tool_use_message(("get_order", {"order_id": "A-1001"})),
    tool_use_message(("get_customer", {"customer_id": "C-77"}), text="Now the customer."),
    text_message("Order A-1001 for Dana Reyes (Globex) has shipped and arrives Thursday."),
]


def kind_of(block: Any) -> str:
    """Our results are plain dicts; Claude's blocks are SDK objects. Both have a type."""
    return block["type"] if isinstance(block, dict) else block.type


def main() -> None:
    header("Lesson 2 - The agent loop", "Each lap: ask Claude, run what it asks, report back.")
    client = lesson_client(CANNED)
    messages: list[dict[str, Any]] = [
        {"role": "user", "content": "Where is order A-1001, and who is it for?"}
    ]

    for lap in range(1, 7):  # a hard cap: never `while True` around a model
        step(f"Lap {lap}: call Claude with {len(messages)} message(s)")
        reply = client.messages.create(
            model=config.MODEL, max_tokens=2048, tools=TOOLS, messages=messages
        )
        messages.append({"role": "assistant", "content": reply.content})  # the WHOLE block list
        print("stop_reason:", reply.stop_reason, "| blocks:", [b.type for b in reply.content])

        if reply.stop_reason != "tool_use":
            print("\nFINAL ANSWER:", text_of(reply))
            break

        results = []
        for block in reply.content:
            if block.type == "tool_use":
                output = REGISTRY[block.name](**block.input)
                print(f"  you run  {block.name}({block.input})  ->  {output}")
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": output})
        messages.append({"role": "user", "content": results})  # ONE message, every result
    else:
        raise RuntimeError("step limit reached: the model never finished")

    step("The transcript you built (this IS the agent's memory)")
    for message in messages:
        content = message["content"]
        kinds = [kind_of(b) for b in content] if isinstance(content, list) else ["text"]
        print(f"  {message['role']:9} {kinds}")
    note(
        "The API is stateless: every lap re-sends this whole list (module 07). Long loops get costly."
    )
    note(
        "Claude called get_customer only AFTER it learned the customer_id. That is the point of an agent."
    )


if __name__ == "__main__":
    run(main)
