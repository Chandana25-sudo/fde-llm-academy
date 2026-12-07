"""Lesson 1 -- what a tool IS: a name, a description and a schema. Claude asks; you run.

    uv run python modules/09_tool_use_and_agents/lesson_01_tool_schema.py

You will see a tool definition built from a Pydantic model, a good definition next to a bad one,
and what Claude sends back when it wants the tool: a ``tool_use`` block. Nothing has run yet.
"""

from pydantic import BaseModel, Field

from academy import config
from academy.fakes import tool_use_message
from academy.runner import header, lesson_client, note, run, show, step


class GetOrder(BaseModel):
    order_id: str = Field(description="Order id such as A-1001")


GOOD = {
    "name": "get_order",
    "description": (
        "Look up ONE customer order by id and return its status, items and delivery estimate. "
        "Use it whenever the customer asks where an order is or what is in it."
    ),
    "input_schema": GetOrder.model_json_schema(),  # the zod -> JSON schema step, again
}
BAD = {
    "name": "run",
    "description": "gets stuff",
    "input_schema": {"type": "object", "properties": {"x": {"type": "string"}}},
}

# What the model "says" offline: a short sentence PLUS a request to run get_order.
CANNED = [tool_use_message(("get_order", {"order_id": "A-1001"}), text="I'll look that order up.")]


def main() -> None:
    header(
        "Lesson 1 - Tool schemas",
        "Claude never runs your code. It asks, with a structured request.",
    )
    client = lesson_client(CANNED)

    step("A tool definition: three fields, schema generated from a Pydantic model")
    show("good tool", GOOD)
    note("Pydantic adds 'title' keys; harmless, and exercise 1 strips them for tidiness.")

    step("Why the bad one fails: Claude chooses tools from the NAME and DESCRIPTION alone")
    show("bad tool", BAD)
    note(
        "'run' + 'gets stuff' + a parameter called x. Claude cannot tell when to use it or what x means."
    )

    step("Send the question WITH the tools")
    reply = client.messages.create(
        model=config.MODEL,
        max_tokens=1024,
        tools=[GOOD],
        messages=[{"role": "user", "content": "Where is order A-1001?"}],
    )
    print("stop_reason:", reply.stop_reason)
    for block in reply.content:
        if block.type == "text":
            print(f"  text      : {block.text}")
        elif block.type == "tool_use":
            print(f"  tool_use  : id={block.id}  name={block.name}  input={block.input}")
    note("stop_reason == 'tool_use' means: YOUR turn. Claude stopped and is waiting for a result.")
    note(
        "block.input is already a dict (the SDK parsed the JSON). Treat it as untrusted input anyway."
    )


if __name__ == "__main__":
    run(main)
