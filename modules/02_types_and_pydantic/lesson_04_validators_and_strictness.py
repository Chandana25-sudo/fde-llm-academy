"""Lesson 4 -- custom validators, validation order, and coercion vs strict mode.

uv run python modules/02_types_and_pydantic/lesson_04_validators_and_strictness.py
"""

from __future__ import annotations

from datetime import date
from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)

from academy.runner import header, note, run, step

ORDER: list[str] = []  # records the order validators run in


class Signup(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)  # strip spaces on every str field

    email: str
    plan: Literal["free", "pro"] = "free"
    seats: int = Field(default=1, ge=1)
    starts_on: date
    ends_on: date | None = None

    @model_validator(mode="before")
    @classmethod
    def log_raw(cls, data):  # sees the RAW input, before any field is touched
        ORDER.append("model before")
        return data

    @field_validator("email", mode="before")
    @classmethod
    def log_before(cls, value):
        ORDER.append("field before")
        return value

    @field_validator("email")  # default mode="after": runs after the type check
    @classmethod
    def normalise_email(cls, value: str) -> str:
        ORDER.append("field after")
        if "@" not in value:
            raise ValueError("must contain '@'")  # a ValueError becomes a ValidationError entry
        return value.lower()

    @model_validator(mode="after")
    def check_dates(self) -> Self:  # sees the finished object: use it for cross-field rules
        ORDER.append("model after")
        if self.ends_on and self.ends_on < self.starts_on:
            raise ValueError("ends_on must not be before starts_on")
        return self


def show_errors(exc: ValidationError) -> None:
    for err in exc.errors():
        where = ".".join(map(str, err["loc"])) or "(whole model)"
        print(f"    {where:<14} {err['msg']}")


def main() -> None:
    header(
        "Lesson 4 - Validators and strictness",
        "Constraints cover most rules; validators cover the rest.",
    )

    step("A field validator cleans a value; a model validator checks fields TOGETHER")
    ok = Signup.model_validate(
        {"email": "  Ada@Example.COM ", "starts_on": "2026-01-15", "seats": "3"}
    )
    print("  ", ok)
    print("  validator order:", " -> ".join(ORDER))
    for bad in (
        {"email": "nobody", "starts_on": "2026-01-15"},
        {"email": "a@b.co", "starts_on": "2026-02-01", "ends_on": "2026-01-01"},
    ):
        try:
            Signup.model_validate(bad)
        except ValidationError as exc:
            show_errors(exc)
    note("Model validators run only if every field passed, so you never see half-built objects.")

    step("Lax mode (default) converts what is safe, and rejects what would lose information")
    for tp, value in [
        (int, "42"),
        (int, 3.0),
        (int, 5.5),
        (bool, "yes"),
        (bool, "maybe"),
        (date, "2026-01-02"),
    ]:
        try:
            result = TypeAdapter(tp).validate_python(value)
        except ValidationError as exc:
            result = f"ERROR {exc.errors()[0]['type']}"
        print(f"  {tp.__name__:<5} <- {value!r:<13} => {result!r}")

    step("A str field does NOT accept a number, even in lax mode")
    try:
        TypeAdapter(str).validate_python(1042)
    except ValidationError as exc:
        print("  str <- 1042 =>", exc.errors()[0]["type"], "-", exc.errors()[0]["msg"])
    note(
        "LLMs often emit an id as a number. Declare str | int and convert on purpose, or fix the prompt."
    )

    step("strict=True turns conversion off (per call, per field, or per model)")
    for value in ("42", 42):
        try:
            print(
                f"  strict int <- {value!r:<5} =>",
                TypeAdapter(int).validate_python(value, strict=True),
            )
        except ValidationError as exc:
            print(f"  strict int <- {value!r:<5} => ERROR", exc.errors()[0]["type"])
    note(
        "Strict is great for data YOU produce. For outside data, lax + good constraints is friendlier."
    )


if __name__ == "__main__":
    run(main)
