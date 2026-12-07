"""Lesson 3 -- Pydantic v2 basics: the zod of Python.

    uv run python modules/02_types_and_pydantic/lesson_03_pydantic_basics.py

zod:       const Ticket = z.object({ ... });   Ticket.parse(data)   type T = z.infer<typeof Ticket>
Pydantic:  class Ticket(BaseModel): ...        Ticket.model_validate(data)   (the class IS the type)
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field, ValidationError

from academy.runner import header, note, run, step


class Priority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Ticket(BaseModel):
    id: str = Field(pattern=r"^T-\d+$", description="Ticket id such as T-1042")
    title: str = Field(min_length=3, max_length=80)
    priority: Priority = Priority.MEDIUM
    tags: list[str] = Field(default_factory=list)  # safe: Pydantic copies mutable defaults too
    seats: int = Field(default=1, ge=1, le=500)


def main() -> None:
    header(
        "Lesson 3 - Pydantic basics", "Declare the shape once; get parsing, validation and docs."
    )

    step("model_validate: a messy dict in, a typed object out")
    raw = {"id": "T-1042", "title": "Printer on fire", "priority": "high", "seats": "5"}
    ticket = Ticket.model_validate(raw)
    print("  ticket          :", ticket)
    print(
        "  seats           :", repr(ticket.seats), "  <- the string '5' was converted to the int 5"
    )
    print("  priority        :", repr(ticket.priority), "  <- the string became an enum member")
    print("  ticket.title    :", ticket.title, "  (attribute access, fully typed)")

    step("model_validate_json: parse JSON text AND validate in one call")
    from_json = Ticket.model_validate_json(
        '{"id": "T-7", "title": "Login broken", "tags": ["auth"]}'
    )
    print("  ", from_json)
    note("This is what you do with an LLM's JSON reply: one call, no json.loads in between.")

    step("model_dump and model_dump_json: back out to plain data")
    print("  python mode:", ticket.model_dump())
    print("  json mode  :", ticket.model_dump(mode="json"), "  <- enum becomes a plain string")
    print("  json text  :", ticket.model_dump_json())
    print("  only what was set:", Ticket(id="T-9", title="Hello").model_dump(exclude_unset=True))

    step("ValidationError reports EVERY problem at once, with a path and a reason")
    try:
        Ticket.model_validate({"id": "1042", "title": "x", "priority": "urgent", "seats": "many"})
    except ValidationError as exc:
        print(f"  {exc.error_count()} errors:")
        for err in exc.errors():
            location = ".".join(str(part) for part in err["loc"])
            print(f"    {location:<9} {err['type']:<22} {err['msg']}")
    note(
        "exc.errors() is a list of dicts (loc, type, msg, input). Log it, or send it back to the LLM."
    )

    step("Defaults are NOT validated, and model_copy(update=...) is NOT validated either")
    unchecked = ticket.model_copy(update={"seats": "lots"})
    print("  model_copy accepted seats =", repr(unchecked.seats), "  <- no validation here!")
    rechecked = ticket.model_dump() | {"seats": "lots"}
    try:
        Ticket.model_validate(rechecked)
    except ValidationError as exc:
        print("  re-validating through model_validate catches it:", exc.errors()[0]["type"])

    step("Models are ordinary objects with extra superpowers")
    print("  field names:", list(Ticket.model_fields))
    print("  seats field:", Ticket.model_fields["seats"])
    note("zod's z.infer disappears: Ticket is both the validator and the type you annotate with.")


if __name__ == "__main__":
    run(main)
