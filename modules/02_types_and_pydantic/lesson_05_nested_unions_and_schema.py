"""Lesson 5 -- nested models, discriminated unions, and JSON Schema (the bridge to tool use).

uv run python modules/02_types_and_pydantic/lesson_05_nested_unions_and_schema.py
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from academy.runner import header, note, run, show_json, step


class Address(BaseModel):
    city: str
    country: Literal["US", "DE", "IN"]


class Customer(BaseModel):
    name: str
    address: Address


class Order(BaseModel):
    customer: Customer
    quantities: list[int]


class EmailEvent(BaseModel):
    kind: Literal["email"]
    to: str
    subject: str


class SmsEvent(BaseModel):
    kind: Literal["sms"]
    to: str
    body: str = Field(max_length=160)


Event = Annotated[EmailEvent | SmsEvent, Field(discriminator="kind")]


class RefundArgs(BaseModel):
    """Issue a refund for one order. Amounts are in US cents."""

    order_id: str = Field(
        pattern=r"^ORD-\d{4,}$", description="The order to refund, like ORD-10042"
    )
    amount_cents: int = Field(gt=0, le=50_000, description="Refund amount in US cents")
    reason: Literal["damaged", "late", "other"] = "other"


def main() -> None:
    header(
        "Lesson 5 - Nested models, unions and JSON Schema",
        "Where Pydantic meets LLM tool definitions.",
    )

    step("Nested models validate recursively, and errors carry the full path")
    try:
        Order.model_validate(
            {
                "customer": {"name": "Ada", "address": {"city": "Pune", "country": "FR"}},
                "quantities": [1, "x"],
            }
        )
    except ValidationError as exc:
        for err in exc.errors():
            print("   ", ".".join(map(str, err["loc"])), "->", err["msg"])

    step("Discriminated union: ONE field (kind) decides which model to use")
    events = TypeAdapter(Event)
    print(
        "  ",
        repr(
            events.validate_python(
                {"kind": "sms", "to": "+1 555 0100", "body": "Your table is ready"}
            )
        ),
    )
    for bad in (
        {"kind": "fax", "to": "x"},
        {"to": "x"},
        {"kind": "sms", "to": "x", "body": "z" * 200},
    ):
        try:
            events.validate_python(bad)
        except ValidationError as exc:
            err = exc.errors()[0]
            print(f"   {err['type']:<20} loc={err['loc']}")
    note(
        "Without a discriminator, a failing union reports errors from EVERY member. With one: just the right one."
    )

    step("model_json_schema(): the model, as JSON Schema")
    schema = RefundArgs.model_json_schema()
    show_json("RefundArgs.model_json_schema()", schema)

    step("That schema IS a Claude tool definition (module 09 does this for real)")
    tool = {"name": "issue_refund", "description": RefundArgs.__doc__, "input_schema": schema}
    print("  tool keys:", sorted(tool), "  | input_schema type:", tool["input_schema"]["type"])

    step("Claude's tool_use input is JSON: validate it with the SAME model")
    for claude_input in (
        {"order_id": "ORD-10042", "amount_cents": "1250", "reason": "damaged"},
        {"order_id": "42", "amount_cents": -5},
    ):
        try:
            args = RefundArgs.model_validate(claude_input)
            print("  valid  :", args)
        except ValidationError as exc:
            problems = "; ".join(f"{err['loc'][0]}: {err['msg']}" for err in exc.errors())
            print("  invalid:", problems)
    note("Send that problems string back as the tool result and the model usually corrects itself.")


if __name__ == "__main__":
    run(main)
