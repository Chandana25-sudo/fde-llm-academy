"""Lesson 3 -- structured output: ask for a Pydantic model, get a validated object back.

    uv run python modules/08_prompting_and_structured_output/lesson_03_structured_output.py

Part 1 uses your normal client. Part 2 uses ``mock_api``: the REAL SDK over a fake network, so you
can read exactly what ``messages.parse`` puts on the wire. (Part 2 never needs credentials.)
"""

from typing import Literal

import anthropic
from anthropic.types import MessageParam
from pydantic import BaseModel, Field

from academy import config
from academy.fakes import message_json, mock_api
from academy.runner import header, lesson_client, note, run, show, step


class Ticket(BaseModel):
    category: Literal["billing", "bug", "feature_request", "other"]
    priority: Literal["low", "normal", "urgent"]
    summary: str = Field(description="At most 20 words")
    needs_human: bool


CANNED = [  # parse() script entries may be a dict, a model instance, or a JSON string
    {
        "category": "billing",
        "priority": "urgent",
        "summary": "Charged twice for Pro.",
        "needs_human": True,
    }
]
MESSAGES: list[MessageParam] = [
    {"role": "user", "content": "<document>\nI was charged twice!\n</document>"}
]


def main() -> None:
    header("Lesson 3 - Structured output", "client.messages.parse(..., output_format=YourModel)")
    client = lesson_client(CANNED)

    step("Your Pydantic model becomes a JSON schema (the zod -> JSON-schema step)")
    show("schema sent to the API", anthropic.transform_schema(Ticket))

    step("Call parse(): the answer is an OBJECT, not text you have to parse")
    reply = client.messages.parse(
        model=config.MODEL, max_tokens=1024, messages=MESSAGES, output_format=Ticket
    )
    ticket = reply.parsed_output
    print(type(ticket).__name__, "->", ticket)
    print("ticket.priority =", ticket.priority, "| needs_human =", ticket.needs_human)
    note("No json.loads, no regex, no 'Here is the JSON:' prefix to strip.")

    step("What really goes over the wire (real SDK, fake network)")
    api = mock_api(message_json(Ticket.model_validate(CANNED[0]).model_dump_json()))
    api.client.messages.parse(
        model=config.MODEL,
        max_tokens=1024,
        messages=MESSAGES,
        output_format=Ticket,
        output_config={"effort": "low"},  # steering depth: the knob that replaced temperature
    )
    config_sent = api.requests[0]["output_config"]
    print("output_config.effort      :", config_sent["effort"])
    print("output_config.format.type :", config_sent["format"]["type"])
    print("schema property names     :", list(config_sent["format"]["schema"]["properties"]))
    note(
        "The SDK turned output_format=Ticket into output_config.format -- a JSON schema the API enforces."
    )

    step("The old knobs are gone -- the real SDK does not even accept them")
    try:
        api.client.messages.create(  # type: ignore[call-arg]
            model=config.MODEL, max_tokens=64, messages=MESSAGES, temperature=0
        )
    except TypeError as exc:
        print("TypeError:", exc)
    note(
        "temperature / top_p / top_k / prefill are removed. Use the prompt, effort, and a schema instead."
    )


if __name__ == "__main__":
    run(main)
