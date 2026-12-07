"""Lesson 4 -- a schema guarantees SHAPE; your validators check MEANING. Repair what fails.

    uv run python modules/08_prompting_and_structured_output/lesson_04_validate_and_retry.py

The reply below has the right shape but the wrong arithmetic. No JSON schema can say
"total must equal the sum of the lines" -- Pydantic can. We then show Claude its own mistake.
"""

import json
from typing import Self

from pydantic import BaseModel, ValidationError, model_validator

from academy import config
from academy.fakes import text_message
from academy.llm import text_of
from academy.runner import header, lesson_client, note, run, show, step


class Line(BaseModel):
    description: str
    cents: int


class Invoice(BaseModel):
    lines: list[Line]
    total_cents: int

    @model_validator(mode="after")
    def total_matches_lines(self) -> Self:
        expected = sum(line.cents for line in self.lines)
        if self.total_cents != expected:
            raise ValueError(
                f"total_cents is {self.total_cents} but the lines add up to {expected}"
            )
        return self


WRONG = '{"lines": [{"description": "Pro plan", "cents": 4900}, {"description": "Support", "cents": 1500}], "total_cents": 6000}'
RIGHT = '{"lines": [{"description": "Pro plan", "cents": 4900}, {"description": "Support", "cents": 1500}], "total_cents": 6400}'
CANNED = [text_message(WRONG), text_message(RIGHT)]


def main() -> None:
    header("Lesson 4 - Validate, then repair")
    client = lesson_client(CANNED)
    messages = [
        {"role": "user", "content": "Extract the invoice as JSON: Pro plan $49.00, Support $15.00."}
    ]

    for attempt in range(1, 4):
        step(f"Attempt {attempt}")
        reply = client.messages.create(model=config.MODEL, max_tokens=1024, messages=messages)
        text = text_of(reply)
        print("reply:", text)
        try:
            invoice = Invoice.model_validate(json.loads(text))
        except ValueError as exc:  # pydantic's ValidationError IS a ValueError (so is bad JSON)
            detail = exc.errors()[0]["msg"] if isinstance(exc, ValidationError) else exc
            print("INVALID ->", detail)
            messages.append({"role": "assistant", "content": text})
            messages.append(
                {
                    "role": "user",
                    "content": f"Your reply was not valid.\n<error>\n{exc}\n</error>\nReply again with ONLY the corrected JSON.",
                }
            )
            continue
        print("VALID   ->", invoice.total_cents, "cents")
        break

    step("The conversation that fixed it (note the roles)")
    show("roles", [m["role"] for m in messages])
    note("The error text is the instruction: Claude sees exactly which rule it broke.")
    note(
        "Cap the attempts (2-3). A model that can't fix it in 3 tries needs a better prompt, not a 4th."
    )


if __name__ == "__main__":
    run(main)
