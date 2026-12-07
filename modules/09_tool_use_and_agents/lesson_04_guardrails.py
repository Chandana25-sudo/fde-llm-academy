"""Lesson 4 -- guardrails: allowlist, argument validation, human approval, and a step cap.

    uv run python modules/09_tool_use_and_agents/lesson_04_guardrails.py

Claude only ASKS; your code decides. Here a (scripted) model tries four things in a row: an
unknown tool, an out-of-range refund, a legitimate refund that needs a human, and finally an
endless loop. Watch which guardrail catches each one.
"""

from typing import Any

from pydantic import BaseModel, Field, ValidationError

from academy import config
from academy.fakes import FakeAnthropic, text_message, tool_use_message
from academy.llm import text_of
from academy.runner import header, lesson_client, note, run, step


class Lookup(BaseModel):
    order_id: str = Field(description="e.g. A-1001")


class Refund(BaseModel):
    order_id: str = Field(description="e.g. A-1001")
    amount: float = Field(gt=0, le=500, description="Dollars. Never above 500.")


# name -> (args model, function, writes?)   <- this dict IS the allowlist
TOOLS = {
    "lookup_order": (Lookup, lambda a: f"{a.order_id}: delivered, $49.00", False),
    "issue_refund": (Refund, lambda a: f"refunded ${a.amount:.2f} on {a.order_id}", True),
}
SCHEMAS = [
    {
        "name": n,
        "description": f"{n.replace('_', ' ')} for a customer order.",
        "input_schema": m.model_json_schema(),
    }
    for n, (m, _, _) in TOOLS.items()
]


def ask_human(name: str, args: dict) -> bool:
    approved = args["amount"] <= 100  # stand-in for a real prompt: Slack button, CLI y/n, ticket
    print(f"      HUMAN: allow {name}({args})?  ->  {'YES' if approved else 'NO'}")
    return approved


def guarded(block) -> dict:
    """Allowlist -> validate -> approve -> run. Every refusal is an is_error result."""

    def err(text: str) -> dict:
        print(f"      BLOCKED: {text}")
        return {"type": "tool_result", "tool_use_id": block.id, "is_error": True, "content": text}

    if block.name not in TOOLS:  # 1. allowlist
        return err(f"Unknown tool '{block.name}'. Available: {', '.join(TOOLS)}")
    model, func, writes = TOOLS[block.name]
    try:  # 2. validate Claude's arguments like any untrusted input
        args = model.model_validate(block.input)
    except ValidationError as exc:
        return err(
            "Invalid arguments: " + "; ".join(f"{e['loc'][0]}: {e['msg']}" for e in exc.errors())
        )
    if writes and not ask_human(
        block.name, args.model_dump()
    ):  # 3. human approval for side effects
        return err("Denied by a human. Do not retry; tell the user.")
    return {"type": "tool_result", "tool_use_id": block.id, "content": func(args)}


def agent(client, question: str, max_steps: int) -> str:
    messages: list[dict[str, Any]] = [{"role": "user", "content": question}]
    for lap in range(1, max_steps + 1):
        reply = client.messages.create(
            model=config.MODEL, max_tokens=2048, tools=SCHEMAS, messages=messages
        )
        messages.append({"role": "assistant", "content": reply.content})
        if reply.stop_reason != "tool_use":
            return text_of(reply)
        if lap == max_steps:  # 4. step cap: out of budget, so do NOT run what we cannot report
            return f"[stopped: step limit {max_steps} reached]"
        print(f"   lap {lap}:", [(b.name, b.input) for b in reply.content if b.type == "tool_use"])
        results = [guarded(b) for b in reply.content if b.type == "tool_use"]
        messages.append({"role": "user", "content": results})
    return "[stopped]"


CANNED = [
    tool_use_message(("delete_order", {"order_id": "A-1001"})),
    tool_use_message(("issue_refund", {"order_id": "A-1001", "amount": 5000})),
    tool_use_message(("issue_refund", {"order_id": "A-1001", "amount": 49})),
    text_message("I refunded $49.00 on A-1001 after a human approved it."),
]


def main() -> None:
    header("Lesson 4 - Guardrails", "Allowlist, validation, approval, step cap: all in YOUR code.")
    step("Part 1: a model that tries things it should not")
    print("FINAL:", agent(lesson_client(CANNED), "Order A-1001 arrived broken. Refund it.", 6))
    note("Each BLOCKED line went back to Claude as is_error, and it adjusted. Nothing crashed.")

    step("Part 2: a model that never stops (scripted on purpose, even in live mode)")
    runaway = FakeAnthropic(
        [tool_use_message(("lookup_order", {"order_id": "A-1001"})) for _ in range(5)]
    )
    print("FINAL:", agent(runaway, "Keep checking forever.", max_steps=3))
    note(
        "Without the cap this is an infinite, billable loop. Cap steps AND consider a token/cost budget."
    )
    note(
        "Read tools run freely; write tools pass a human. 'Safe by default' means that split exists."
    )


if __name__ == "__main__":
    run(main)
