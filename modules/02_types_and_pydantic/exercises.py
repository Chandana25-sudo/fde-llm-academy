"""Module 02 -- YOUR exercises. Implement each one, then run:

    uv run academy test 2        # stops at the first failure, with a readable message

Work top to bottom (easy to hard). Stuck? Read the hint under the item, re-read the matching
section of README.md, and only then peek at solutions.py.

No API and no client here: this module is about modelling data. Pydantic v2 is the library.
"""

from __future__ import annotations

import inspect  # noqa: F401  (exercise 8 may use inspect.cleandoc)
import json  # noqa: F401  (handy for exercise 6, parsing JSON text)
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field  # noqa: F401  (exercise 1)
from enum import StrEnum
from typing import Annotated, Any, Literal, Protocol, runtime_checkable  # noqa: F401

from pydantic import (  # noqa: F401  (you will need most of these)
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)


# --------------------------------------------------------------------------- exercise 1 ----
class LineItem:
    """REPLACE this class with a FROZEN dataclass:

        description: str
        quantity: int = 1
        unit_price_cents: int = 0

    * ``__post_init__`` raises ``ValueError`` if ``quantity < 1`` or ``unit_price_cents < 0``
    * a read-only ``total_cents`` property: ``quantity * unit_price_cents``

    Money is stored as INTEGER cents: floats cannot represent 0.10 exactly (module 01, gotchas).
    ``frozen=True`` makes instances immutable and hashable, like a TypeScript ``readonly`` object.
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise NotImplementedError("exercise 1: LineItem (make it a frozen dataclass)")


class Invoice:
    """REPLACE this class with a (non-frozen) dataclass:

        customer: str
        items: list[LineItem]   -- every Invoice gets its OWN list (``field(default_factory=list)``)

    Methods / properties:
      * ``add(item)``            append a LineItem
      * ``total_cents``          property: the sum of the items' ``total_cents`` (0 when empty)
      * ``format_total()``       "$1,234.50" style: dollars with thousands separators, 2 decimals
    """

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        raise NotImplementedError("exercise 1: Invoice (make it a dataclass)")


# --------------------------------------------------------------------------- exercise 2 ----
class Priority(StrEnum):
    """Given. A StrEnum: members ARE strings, so ``Priority.HIGH == "high"``."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


PRIORITY_ALIASES: dict[str, Priority] = {
    "p0": Priority.URGENT,
    "p1": Priority.HIGH,
    "p2": Priority.MEDIUM,
    "p3": Priority.LOW,
}


def parse_priority(value: str | Priority) -> Priority:
    """Turn messy input into a ``Priority``.

      * a ``Priority`` member is returned as it is
      * a string is stripped and lowercased, then matched against the enum VALUES
        (``"  HIGH "`` -> ``Priority.HIGH``) or against ``PRIORITY_ALIASES`` (``"P1"`` -> HIGH)
      * anything else (unknown text, ``None``, a number) -> ``ValueError`` whose message is exactly
            ``unknown priority 'x'; expected one of: low, medium, high, urgent``
        (``'x'`` is ``repr`` of the input; the list follows the enum's definition order)

    Hint: ``Priority(text)`` raises ValueError for you; catch it and raise your own message.
    """
    raise NotImplementedError("exercise 2: parse_priority")


# --------------------------------------------------------------------------- exercise 3 ----
class Notifier(Protocol):
    """REPLACE the body: make this a ``@runtime_checkable`` Protocol with ONE method

        def send(self, to: str, message: str) -> bool: ...

    Any object with a ``send`` method then counts as a Notifier -- no inheritance, like a TS
    interface. ``runtime_checkable`` is what lets ``isinstance(obj, Notifier)`` work.
    """


def broadcast(notifiers: Iterable[object], to: str, message: str) -> int:
    """Send ``message`` to ``to`` through every notifier; return how many returned ``True``.

    Fail early: check EVERY object with ``isinstance(n, Notifier)`` BEFORE sending anything. If one
    does not conform, raise ``TypeError(f"{n!r} does not implement Notifier")`` and send nothing
    at all (a half-sent broadcast is worse than none). Accepts any iterable, including generators.
    """
    raise NotImplementedError("exercise 3: broadcast")


# --------------------------------------------------------------------------- exercise 4 ----
class Ticket(BaseModel):
    """REPLACE this body with a Pydantic model (the zod schema of a support ticket).

    Config: strip whitespace on every string; unknown fields are an error (``extra="forbid"``).

    Fields:
      * ``id: str``                 must match ``^T-\\d{1,6}$``                     (required)
      * ``title: str``              3 to 80 characters AFTER stripping           (required)
      * ``priority: Priority``      default ``Priority.MEDIUM``
      * ``tags: list[str]``         default empty; every tag stripped + lowercased, blanks dropped,
                                    duplicates removed keeping FIRST-seen order; more than 5
                                    tags -> a validation error
      * ``customer_email: str | None``  default None; when given: lowercased and it must look like
                                    ``local@domain.tld`` (exactly one "@", non-empty local part,
                                    a "." in the domain), else a validation error
      * ``seats: int``              default 1, between 1 and 500 inclusive

    Cross-field rule (``@model_validator(mode="after")``): an URGENT ticket must have a
    ``customer_email`` -> error message ``urgent tickets need a customer_email``.

    Hints: ``Field(pattern=..., min_length=..., ge=...)``; ``@field_validator("tags")`` with
    ``@classmethod``; raise ``ValueError`` inside validators (Pydantic wraps it). Give validators
    names WITHOUT a leading underscore.
    """


# --------------------------------------------------------------------------- exercise 5 ----
@dataclass
class ParseReport:
    """Given. The result of parsing many rows: the good ones and a message for each bad one."""

    tickets: list[Ticket]
    errors: list[str]


def summarize_errors(exc: ValidationError) -> list[str]:
    """One short human-readable string per validation error: ``"<where>: <message>"``.

      * ``<where>`` is ``err["loc"]`` joined with "." -- list indexes included (``"tags.1"``)
      * an EMPTY loc (a model-level failure, or input that is not a dict) is shown as ``"(row)"``
      * Pydantic prefixes messages from YOUR validators with ``"Value error, "``: remove it

        title: String should have at least 3 characters
        (row): urgent tickets need a customer_email

    Hint: ``exc.errors()`` returns a list of dicts with ``loc``, ``msg``, ``type``.
    """
    raise NotImplementedError("exercise 5: summarize_errors")


def parse_tickets(rows: Iterable[Mapping[str, Any]]) -> ParseReport:
    """Validate every row as a ``Ticket``. A bad row must NOT stop the others.

    Good rows -> ``tickets`` (same order as the input). Each bad row adds ONE string to ``errors``:
    ``"row 2: title: String should have at least 3 characters; seats: Input should be ..."``
    (rows are numbered from 1; the per-field summaries come from ``summarize_errors`` joined
    with "; "). A row that is not even a dict (``None``, a string) is just another bad row.
    """
    raise NotImplementedError("exercise 5: parse_tickets")


# --------------------------------------------------------------------------- exercise 6 ----
class EmailEvent(BaseModel):
    """Given."""

    kind: Literal["email"]
    to: str
    subject: str


class SmsEvent(BaseModel):
    """Given."""

    kind: Literal["sms"]
    to: str
    body: str = Field(max_length=160)


class WebhookEvent(BaseModel):
    """Given."""

    kind: Literal["webhook"]
    url: str
    payload: dict[str, Any] = Field(default_factory=dict)


# The tag field "kind" decides which model validates the rest (a discriminated union).
Event = Annotated[EmailEvent | SmsEvent | WebhookEvent, Field(discriminator="kind")]


def parse_event(raw: Mapping[str, Any] | str) -> EmailEvent | SmsEvent | WebhookEvent:
    """Validate ``raw`` into the right event model using the ``kind`` discriminator.

    * a ``dict``-like ``raw`` is validated as Python data, a ``str`` as JSON text
    * an unknown or missing ``kind``, or a bad field, raises ``pydantic.ValidationError``
    * build ONE ``TypeAdapter(Event)`` at module level and reuse it (creating adapters is not free)

    Hint: ``TypeAdapter.validate_python`` and ``TypeAdapter.validate_json``.
    """
    raise NotImplementedError("exercise 6: parse_event")


def describe_event(event: EmailEvent | SmsEvent | WebhookEvent) -> str:
    """One line per event, chosen with structural pattern matching (``match`` / ``case``):

        EmailEvent   -> "email to ada@example.com: Welcome"
        SmsEvent     -> "sms to +1 555 0100 (19 chars)"      (the length of the body)
        WebhookEvent -> "webhook POST https://x.test/h with 2 keys"   (the size of payload)

    Anything else -> ``TypeError``.

    Hint: ``match event:`` with ``case EmailEvent(to=to, subject=subject):`` class patterns.
    """
    raise NotImplementedError("exercise 6: describe_event")


# --------------------------------------------------------------------------- exercise 7 ----
def strip_titles(schema: Any) -> Any:
    """Return a deep copy of a JSON Schema with every ``"title"`` ANNOTATION removed.

    Pydantic adds ``"title": "Order Id"`` to every field. It is noise: it costs tokens when you
    send the schema to Claude and teaches the model nothing.

        {"title": "Order", "type": "object",
         "properties": {"order_id": {"title": "Order Id", "type": "string"}}}
        ->
        {"type": "object", "properties": {"order_id": {"type": "string"}}}

    THE TRAP: a model can have a FIELD called ``title`` (the Ticket from exercise 4 does). Inside
    ``"properties"`` that key is a field name whose value is a sub-schema (a dict) and MUST stay.
    Rule: drop a ``"title"`` key only when its value is a ``str``.

    Walk dicts and lists recursively (``$defs`` included); return scalars unchanged; never modify
    the input.
    """
    raise NotImplementedError("exercise 7: strip_titles")


# --------------------------------------------------------------------------- exercise 8 ----
def tool_definition(
    model: type[BaseModel], *, name: str, description: str | None = None
) -> dict[str, Any]:
    """Build a Claude tool definition from a Pydantic model (module 09 sends exactly this).

        {"name": name, "description": description, "input_schema": <the model's schema>}

    * ``input_schema`` is ``strip_titles(model.model_json_schema())``
    * ``description``: use the argument; if it is ``None`` fall back to the model's docstring
      (``inspect.cleandoc(model.__doc__)``); if there is neither, or it is blank ->
      ``ValueError`` (a tool with no description is almost unusable for the model)
    * a blank ``name`` (empty or only spaces) -> ``ValueError``
    * the result must survive ``json.dumps`` unchanged in meaning (plain dicts/lists/strings)

    Hint: ``model.__doc__`` can be ``None``.
    """
    raise NotImplementedError("exercise 8: tool_definition")
