"""Module 02 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare."""

from __future__ import annotations

import copy
import inspect
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Annotated, Any, Literal, Protocol, Self, runtime_checkable

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)


# --------------------------------------------------------------------------- exercise 1 ----
@dataclass(frozen=True)
class LineItem:
    description: str
    quantity: int = 1
    unit_price_cents: int = 0  # integer cents: floats cannot represent 0.10 exactly

    def __post_init__(self) -> None:
        # frozen dataclasses can still VALIDATE in __post_init__; they just cannot assign here
        if self.quantity < 1:
            raise ValueError(f"quantity must be >= 1, got {self.quantity}")
        if self.unit_price_cents < 0:
            raise ValueError(f"unit_price_cents must be >= 0, got {self.unit_price_cents}")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


@dataclass
class Invoice:
    customer: str
    items: list[LineItem] = field(default_factory=list)  # a NEW list per Invoice

    def add(self, item: LineItem) -> None:
        self.items.append(item)

    @property
    def total_cents(self) -> int:
        return sum(item.total_cents for item in self.items)

    def format_total(self) -> str:
        return f"${self.total_cents / 100:,.2f}"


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
    if isinstance(value, Priority):
        return value
    if isinstance(value, str):
        text = value.strip().lower()
        if text in PRIORITY_ALIASES:
            return PRIORITY_ALIASES[text]
        try:
            return Priority(text)
        except ValueError:
            pass  # fall through to the friendly message below
    allowed = ", ".join(p.value for p in Priority)
    raise ValueError(f"unknown priority {value!r}; expected one of: {allowed}")


# --------------------------------------------------------------------------- exercise 3 ----
@runtime_checkable
class Notifier(Protocol):
    def send(self, to: str, message: str) -> bool: ...


def broadcast(notifiers: Iterable[object], to: str, message: str) -> int:
    pool = list(notifiers)  # materialise: a generator could only be walked once
    for notifier in pool:  # check everything BEFORE sending anything
        if not isinstance(notifier, Notifier):
            raise TypeError(f"{notifier!r} does not implement Notifier")
    return sum(1 for notifier in pool if notifier.send(to, message))  # type: ignore[attr-defined]


# --------------------------------------------------------------------------- exercise 4 ----
class Ticket(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    id: str = Field(pattern=r"^T-\d{1,6}$")
    title: str = Field(min_length=3, max_length=80)
    priority: Priority = Priority.MEDIUM
    tags: list[str] = Field(default_factory=list)
    customer_email: str | None = None
    seats: int = Field(default=1, ge=1, le=500)

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, tags: list[str]) -> list[str]:
        cleaned: list[str] = []
        for tag in tags:
            tag = tag.strip().lower()
            if tag and tag not in cleaned:  # a list keeps first-seen order (a set would not)
                cleaned.append(tag)
        if len(cleaned) > 5:
            raise ValueError("at most 5 tags are allowed")
        return cleaned

    @field_validator("customer_email")
    @classmethod
    def check_email(cls, email: str | None) -> str | None:
        if email is None:
            return None
        email = email.lower()
        local, at, domain = email.partition("@")
        if not local or not at or "@" in domain or "." not in domain:
            raise ValueError("must look like name@domain.tld")
        return email

    @model_validator(mode="after")
    def urgent_needs_email(self) -> Self:
        if self.priority == Priority.URGENT and not self.customer_email:
            raise ValueError("urgent tickets need a customer_email")
        return self


# --------------------------------------------------------------------------- exercise 5 ----
@dataclass
class ParseReport:
    """Given. The result of parsing many rows: the good ones and a message for each bad one."""

    tickets: list[Ticket]
    errors: list[str]


def summarize_errors(exc: ValidationError) -> list[str]:
    summaries = []
    for err in exc.errors():
        where = ".".join(str(part) for part in err["loc"]) or "(row)"
        message = err["msg"].removeprefix("Value error, ")
        summaries.append(f"{where}: {message}")
    return summaries


def parse_tickets(rows: Iterable[Mapping[str, Any]]) -> ParseReport:
    tickets: list[Ticket] = []
    errors: list[str] = []
    for number, row in enumerate(rows, start=1):
        try:
            tickets.append(Ticket.model_validate(row))
        except ValidationError as exc:  # only validation problems: real bugs should still crash
            errors.append(f"row {number}: " + "; ".join(summarize_errors(exc)))
    return ParseReport(tickets=tickets, errors=errors)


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

_EVENT_ADAPTER: TypeAdapter[Any] = TypeAdapter(Event)  # built once, reused for every call


def parse_event(raw: Mapping[str, Any] | str) -> EmailEvent | SmsEvent | WebhookEvent:
    if isinstance(raw, str):
        return _EVENT_ADAPTER.validate_json(raw)
    return _EVENT_ADAPTER.validate_python(raw)


def describe_event(event: EmailEvent | SmsEvent | WebhookEvent) -> str:
    match event:
        case EmailEvent(to=to, subject=subject):
            return f"email to {to}: {subject}"
        case SmsEvent(to=to, body=body):
            return f"sms to {to} ({len(body)} chars)"
        case WebhookEvent(url=url, payload=payload):
            return f"webhook POST {url} with {len(payload)} keys"
        case _:
            raise TypeError(f"not an event: {event!r}")


# --------------------------------------------------------------------------- exercise 7 ----
def strip_titles(schema: Any) -> Any:
    if isinstance(schema, dict):
        return {
            key: strip_titles(value)
            for key, value in schema.items()
            # "title" is an annotation only when its value is a string. Inside "properties" a field
            # NAMED title maps to a dict (its sub-schema) and has to survive.
            if not (key == "title" and isinstance(value, str))
        }
    if isinstance(schema, list):
        return [strip_titles(item) for item in schema]
    return copy.deepcopy(schema)


# --------------------------------------------------------------------------- exercise 8 ----
def tool_definition(
    model: type[BaseModel], *, name: str, description: str | None = None
) -> dict[str, Any]:
    if not name.strip():
        raise ValueError("a tool needs a name")
    if description is None and model.__doc__:
        description = inspect.cleandoc(model.__doc__)
    if not description or not description.strip():
        raise ValueError(f"tool {name!r} needs a description (argument or model docstring)")
    return {
        "name": name,
        "description": description,
        "input_schema": strip_titles(model.model_json_schema()),
    }
