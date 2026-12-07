"""Lesson 3 -- validate with Pydantic, and quarantine what fails instead of crashing.

    uv run python modules/06_data_and_sql/lesson_03_validate_and_quarantine.py

Cleaning makes values CONSISTENT. Validation decides whether a row is ACCEPTABLE. Keep them
apart: cleaners never raise, the validator never fixes. TS analogy: Pydantic is zod;
``model_validate`` is ``schema.safeParse`` -- except the errors are an exception you catch.
"""

import json
from typing import Literal

from pydantic import BaseModel, Field, ValidationError, field_validator

from academy.runner import header, note, run, show, step


class Customer(BaseModel):
    customer_id: str = Field(pattern=r"^C-\d{4,}$")
    email: str
    plan: Literal["free", "pro", "enterprise"]
    arr_cents: int = Field(ge=0)

    @field_validator("email")
    @classmethod
    def looks_like_an_email(cls, value: str) -> str:
        if "@" not in value or "." not in value.split("@")[-1]:
            raise ValueError("not an email address")
        return value


ROWS = [
    {"customer_id": "C-1001", "email": "dana@example.com", "plan": "pro", "arr_cents": 1200000},
    {
        "customer_id": "C-1002",
        "email": "marcus-at-example.com",
        "plan": "gold",
        "arr_cents": 840000,
    },
    {"customer_id": "C-1003", "email": "aiko@example.test", "plan": "free", "arr_cents": "0"},
    {"customer_id": "C-1004", "email": "sofia@example.com", "plan": "pro", "arr_cents": -500},
    {"customer_id": "1005", "email": "lena@example.net", "plan": "pro"},
]


def main() -> None:
    header("Lesson 3 - Validate and quarantine")

    step("One bad row: Pydantic reports EVERY problem, not just the first")
    try:
        Customer.model_validate(ROWS[1])
    except ValidationError as exc:
        for err in exc.errors():
            print(f"  field={err['loc']!s:16} type={err['type']:14} msg={err['msg']}")
    note(
        "exc.errors() is structured data: loc (which field), type (machine code), msg (for humans)."
    )

    step("Lax mode converts what it safely can")
    ok = Customer.model_validate(ROWS[2])
    print(f"arr_cents was the string '0', now {ok.arr_cents!r} ({type(ok.arr_cents).__name__})")
    note("'0' -> 0 is fine, '12.50' for an int field is not. Pydantic coerces; it does not guess.")

    step("The quarantine pattern: split the batch, never crash it, never silently drop")
    good: list[Customer] = []
    rejected: list[dict] = []
    for index, row in enumerate(ROWS):
        try:
            good.append(Customer.model_validate(row))
        except ValidationError as exc:
            reasons = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
            rejected.append(
                {"row": index, "customer_id": row.get("customer_id"), "reasons": reasons}
            )
    print(f"accepted {len(good)}, rejected {len(rejected)}")
    show("rejects (this is what you send back to the customer)", rejected)

    step("Valid objects serialise cleanly -- ready for the database or an API")
    print(json.dumps(good[0].model_dump()))
    note(
        "Counts at every stage (read / accepted / rejected / loaded) are your reconciliation report."
    )
    note(
        "A reject file is a DELIVERABLE: the customer fixes the source system, you re-run the load."
    )


if __name__ == "__main__":
    run(main)
