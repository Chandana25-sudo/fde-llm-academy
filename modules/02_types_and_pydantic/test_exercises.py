"""Tests for module 02. Run:  uv run academy test 2

Pure Python plus Pydantic: no network, no API key. Failure messages say what to fix.
"""

from __future__ import annotations

import dataclasses
import json

import pytest
from pydantic import BaseModel, Field, ValidationError, model_validator


# ---------------------------------------------------------------------------- exercise 1 ----
def test_line_item_total_and_defaults(ex):
    item = ex.LineItem("Widget", 3, 250)
    assert item.total_cents == 750
    default = ex.LineItem("Support")
    assert (default.quantity, default.unit_price_cents, default.total_cents) == (1, 0, 0)


def test_line_item_is_a_frozen_dataclass(ex):
    item = ex.LineItem("Widget", 2, 100)
    assert dataclasses.is_dataclass(item), "use @dataclass"
    with pytest.raises(dataclasses.FrozenInstanceError):
        item.quantity = 5  # pyright: ignore[reportAttributeAccessIssue]  (frozen: this must raise)
    assert item == ex.LineItem("Widget", 2, 100)
    assert len({item, ex.LineItem("Widget", 2, 100)}) == 1, "frozen dataclasses are hashable"


def test_line_item_validates_in_post_init(ex):
    with pytest.raises(ValueError):
        ex.LineItem("Widget", 0, 100)
    with pytest.raises(ValueError):
        ex.LineItem("Widget", 1, -1)


def test_invoice_totals_and_formatting(ex):
    invoice = ex.Invoice("Acme")
    assert invoice.total_cents == 0
    assert invoice.format_total() == "$0.00"
    invoice.add(ex.LineItem("Seat", 10, 12_345))
    invoice.add(ex.LineItem("Setup", 1, 5_000))
    assert invoice.total_cents == 128_450
    assert invoice.format_total() == "$1,284.50"


def test_invoices_do_not_share_their_item_list(ex):
    first, second = ex.Invoice("Acme"), ex.Invoice("Globex")
    first.add(ex.LineItem("Seat", 1, 100))
    assert second.items == [], "use field(default_factory=list), not a bare []"
    assert ex.Invoice("Initech", [ex.LineItem("A", 1, 1)]).total_cents == 1


# ---------------------------------------------------------------------------- exercise 2 ----
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("high", "high"),
        ("  HIGH ", "high"),
        ("Urgent", "urgent"),
        ("P1", "high"),
        (" p0", "urgent"),
        ("p3", "low"),
    ],
)
def test_parse_priority_accepts_messy_input(ex, text, expected):
    result = ex.parse_priority(text)
    assert result is ex.Priority(expected)


def test_parse_priority_passes_members_through(ex):
    assert ex.parse_priority(ex.Priority.LOW) is ex.Priority.LOW


@pytest.mark.parametrize("bad", ["critical", "", "p9", None, 3])
def test_parse_priority_rejects_the_rest_with_a_helpful_message(ex, bad):
    with pytest.raises(ValueError) as info:
        ex.parse_priority(bad)
    assert str(info.value) == (
        f"unknown priority {bad!r}; expected one of: low, medium, high, urgent"
    )


# ---------------------------------------------------------------------------- exercise 3 ----
class Recorder:
    def __init__(self, ok: bool = True) -> None:
        self.ok = ok
        self.sent: list[tuple[str, str]] = []

    def send(self, to: str, message: str) -> bool:
        self.sent.append((to, message))
        return self.ok


def test_notifier_is_a_runtime_checkable_protocol(ex):
    assert isinstance(Recorder(), ex.Notifier)
    assert not isinstance(object(), ex.Notifier)
    assert not isinstance("send", ex.Notifier)


def test_broadcast_counts_successes(ex):
    good, flaky = Recorder(), Recorder(ok=False)
    assert ex.broadcast([good, flaky, Recorder()], "ada", "hello") == 2
    assert good.sent == [("ada", "hello")]
    assert flaky.sent == [("ada", "hello")], "every notifier is tried, even after a failure"


def test_broadcast_fails_early_and_sends_nothing(ex):
    first = Recorder()
    with pytest.raises(TypeError, match="does not implement Notifier"):
        ex.broadcast([first, object()], "ada", "hello")
    assert first.sent == [], "check ALL notifiers before sending to ANY"


def test_broadcast_accepts_a_generator(ex):
    recorders = [Recorder(), Recorder()]
    assert ex.broadcast((r for r in recorders), "x", "y") == 2


# ---------------------------------------------------------------------------- exercise 4 ----
def test_ticket_minimal_and_defaults(ex):
    ticket = ex.Ticket(id="T-1", title="Printer jam")
    assert ticket.priority is ex.Priority.MEDIUM
    assert ticket.tags == []
    assert ticket.customer_email is None
    assert ticket.seats == 1


def test_ticket_coerces_and_normalises(ex):
    ticket = ex.Ticket.model_validate(
        {
            "id": "T-42",
            "title": "  Login broken  ",
            "priority": "high",
            "tags": [" Auth ", "auth", "UI", "", "ui", "Billing"],
            "customer_email": "Ada@Example.COM",
            "seats": "7",
        }
    )
    assert ticket.title == "Login broken"
    assert ticket.priority is ex.Priority.HIGH
    assert ticket.tags == ["auth", "ui", "billing"], "lowercase, drop blanks, keep first-seen order"
    assert ticket.customer_email == "ada@example.com"
    assert ticket.seats == 7


@pytest.mark.parametrize("bad_id", ["42", "T-", "t-1", "T-1234567", "T-12a"])
def test_ticket_id_pattern(ex, bad_id):
    with pytest.raises(ValidationError):
        ex.Ticket(id=bad_id, title="Valid title")


def test_ticket_title_length_is_checked_after_stripping(ex):
    with pytest.raises(ValidationError):
        ex.Ticket(id="T-1", title="  ab  ")
    with pytest.raises(ValidationError):
        ex.Ticket(id="T-1", title="x" * 81)
    assert ex.Ticket(id="T-1", title="x" * 80).title == "x" * 80


def test_ticket_rejects_unknown_priority_and_extra_fields(ex):
    with pytest.raises(ValidationError):
        ex.Ticket(id="T-1", title="Valid title", priority="whenever")
    with pytest.raises(ValidationError) as info:
        ex.Ticket.model_validate({"id": "T-1", "title": "Valid title", "colour": "red"})
    assert info.value.errors()[0]["type"] == "extra_forbidden"


def test_ticket_tag_limit(ex):
    ex.Ticket(id="T-1", title="Valid title", tags=list("abcde"))  # exactly 5 is fine
    with pytest.raises(ValidationError):
        ex.Ticket(id="T-1", title="Valid title", tags=list("abcdef"))


@pytest.mark.parametrize("bad", ["nobody", "@x.com", "a@b", "a@@b.com", "a@b@c.com"])
def test_ticket_email_must_look_like_an_email(ex, bad):
    with pytest.raises(ValidationError):
        ex.Ticket(id="T-1", title="Valid title", customer_email=bad)


@pytest.mark.parametrize("seats", [0, 501, "abc"])
def test_ticket_seats_bounds(ex, seats):
    with pytest.raises(ValidationError):
        ex.Ticket(id="T-1", title="Valid title", seats=seats)


def test_urgent_tickets_need_an_email(ex):
    with pytest.raises(ValidationError) as info:
        ex.Ticket(id="T-1", title="Valid title", priority="urgent")
    assert "urgent tickets need a customer_email" in str(info.value)
    ok = ex.Ticket(id="T-1", title="Valid title", priority="urgent", customer_email="a@b.co")
    assert ok.priority is ex.Priority.URGENT


def test_ticket_json_round_trip(ex):
    ticket = ex.Ticket.model_validate_json('{"id": "T-5", "title": "Valid title", "seats": 3}')
    assert ticket.seats == 3
    assert ticket.model_dump(mode="json")["priority"] == "medium"


# ---------------------------------------------------------------------------- exercise 5 ----
class _Local(BaseModel):
    name: str = Field(min_length=3)
    tags: list[int] = Field(default_factory=list)

    @model_validator(mode="after")
    def never_ok_if_secret(self):
        if self.name == "secret":
            raise ValueError("that name is reserved")
        return self


def _error_of(data) -> ValidationError:
    with pytest.raises(ValidationError) as info:
        _Local.model_validate(data)
    return info.value


def test_summarize_errors_field_paths_and_messages(ex):
    summary = ex.summarize_errors(_error_of({"name": "x", "tags": [1, "z"]}))
    assert summary[0] == "name: String should have at least 3 characters"
    assert summary[1].startswith("tags.1: Input should be a valid integer")
    assert len(summary) == 2


def test_summarize_errors_strips_value_error_prefix_and_names_the_row(ex):
    assert ex.summarize_errors(_error_of({"name": "secret"})) == ["(row): that name is reserved"]


def test_summarize_errors_for_input_that_is_not_a_dict(ex):
    summary = ex.summarize_errors(_error_of("junk"))
    assert len(summary) == 1
    assert summary[0].startswith("(row): Input should be a valid dictionary")


def test_parse_tickets_keeps_good_rows_and_reports_bad_ones(ex):
    rows = [
        {"id": "T-1", "title": "First ticket"},
        {"id": "T-2", "title": "x", "seats": "many"},
        {"id": "T-3", "title": "Third ticket", "priority": "high"},
        None,
        {"id": "T-5", "title": "Urgent one", "priority": "urgent"},
    ]
    report = ex.parse_tickets(rows)
    assert [t.id for t in report.tickets] == ["T-1", "T-3"]
    assert len(report.errors) == 3
    assert report.errors[0].startswith("row 2: ")
    assert "title: String should have at least 3 characters" in report.errors[0]
    assert "seats: " in report.errors[0]
    assert "; " in report.errors[0], "join the per-field summaries with '; '"
    assert report.errors[1].startswith("row 4: (row): ")
    assert report.errors[2] == "row 5: (row): urgent tickets need a customer_email"


def test_parse_tickets_empty_and_generator_input(ex):
    empty = ex.parse_tickets([])
    assert (empty.tickets, empty.errors) == ([], [])
    report = ex.parse_tickets({"id": f"T-{n}", "title": "Valid title"} for n in range(1, 4))
    assert len(report.tickets) == 3


# ---------------------------------------------------------------------------- exercise 6 ----
def test_parse_event_picks_the_model_from_kind(ex):
    assert isinstance(
        ex.parse_event({"kind": "email", "to": "a@b.co", "subject": "Hi"}), ex.EmailEvent
    )
    sms = ex.parse_event({"kind": "sms", "to": "+1 555 0100", "body": "Ready"})
    assert isinstance(sms, ex.SmsEvent)
    hook = ex.parse_event({"kind": "webhook", "url": "https://x.test/h"})
    assert isinstance(hook, ex.WebhookEvent)
    assert hook.payload == {}


def test_parse_event_accepts_json_text(ex):
    event = ex.parse_event('{"kind": "sms", "to": "x", "body": "hello"}')
    assert isinstance(event, ex.SmsEvent)
    assert event.body == "hello"


def test_parse_event_unknown_or_missing_kind(ex):
    with pytest.raises(ValidationError) as info:
        ex.parse_event({"kind": "fax", "to": "x"})
    assert info.value.errors()[0]["type"] == "union_tag_invalid"
    with pytest.raises(ValidationError) as info:
        ex.parse_event({"to": "x"})
    assert info.value.errors()[0]["type"] == "union_tag_not_found"


def test_parse_event_errors_point_into_the_chosen_model(ex):
    with pytest.raises(ValidationError) as info:
        ex.parse_event({"kind": "sms", "to": "x", "body": "z" * 161})
    assert info.value.errors()[0]["loc"] == ("sms", "body")


def test_describe_event(ex):
    assert (
        ex.describe_event(
            ex.parse_event({"kind": "email", "to": "ada@example.com", "subject": "Welcome"})
        )
        == "email to ada@example.com: Welcome"
    )
    assert (
        ex.describe_event(
            ex.parse_event({"kind": "sms", "to": "+1 555 0100", "body": "Your table is ready"})
        )
        == "sms to +1 555 0100 (19 chars)"
    )
    hook = ex.parse_event(
        {"kind": "webhook", "url": "https://x.test/h", "payload": {"a": 1, "b": 2}}
    )
    assert ex.describe_event(hook) == "webhook POST https://x.test/h with 2 keys"
    with pytest.raises(TypeError):
        ex.describe_event("not an event")


# ---------------------------------------------------------------------------- exercise 7 ----
def test_strip_titles_removes_annotations_everywhere(ex):
    schema = {
        "title": "Order",
        "type": "object",
        "properties": {
            "order_id": {"title": "Order Id", "type": "string"},
            "items": {"title": "Items", "type": "array", "items": {"$ref": "#/$defs/Item"}},
        },
        "$defs": {"Item": {"title": "Item", "type": "object", "properties": {}}},
    }
    assert ex.strip_titles(schema) == {
        "type": "object",
        "properties": {
            "order_id": {"type": "string"},
            "items": {"type": "array", "items": {"$ref": "#/$defs/Item"}},
        },
        "$defs": {"Item": {"type": "object", "properties": {}}},
    }


def test_strip_titles_keeps_a_field_that_is_named_title(ex):
    class Doc(BaseModel):
        title: str
        pages: int = 1

    schema = ex.strip_titles(Doc.model_json_schema())
    assert "title" not in schema, "the model-level title annotation must go"
    assert "title" in schema["properties"], "a FIELD called title must stay"
    assert schema["properties"]["title"] == {"type": "string"}
    assert schema["required"] == ["title"]


def test_strip_titles_walks_lists_and_leaves_scalars_and_input_alone(ex):
    schema = {"anyOf": [{"title": "A", "type": "string"}, {"type": "null"}], "default": "title"}
    original = json.loads(json.dumps(schema))
    assert ex.strip_titles(schema) == {
        "anyOf": [{"type": "string"}, {"type": "null"}],
        "default": "title",
    }
    assert schema == original, "do not modify the input"
    assert ex.strip_titles(5) == 5


# ---------------------------------------------------------------------------- exercise 8 ----
class _Refund(BaseModel):
    """Issue a refund for one order."""

    order_id: str = Field(description="Order id such as ORD-1")
    amount_cents: int = Field(gt=0)


class _NoDocs(BaseModel):
    x: int


def test_tool_definition_shape(ex):
    tool = ex.tool_definition(_Refund, name="issue_refund", description="Refund an order")
    assert set(tool) == {"name", "description", "input_schema"}
    assert tool["name"] == "issue_refund"
    assert tool["description"] == "Refund an order"
    schema = tool["input_schema"]
    assert schema["type"] == "object"
    assert schema["required"] == ["order_id", "amount_cents"]
    assert schema["properties"]["amount_cents"]["exclusiveMinimum"] == 0
    assert "title" not in schema["properties"]["order_id"], "titles should be stripped"


def test_tool_definition_falls_back_to_the_docstring(ex):
    tool = ex.tool_definition(_Refund, name="issue_refund")
    assert tool["description"] == "Issue a refund for one order."


def test_tool_definition_is_plain_json(ex):
    tool = ex.tool_definition(_Refund, name="issue_refund")
    assert json.loads(json.dumps(tool)) == tool


def test_tool_definition_rejects_missing_name_or_description(ex):
    with pytest.raises(ValueError):
        ex.tool_definition(_NoDocs, name="lookup")
    with pytest.raises(ValueError):
        ex.tool_definition(_NoDocs, name="lookup", description="   ")
    with pytest.raises(ValueError):
        ex.tool_definition(_Refund, name="  ")
