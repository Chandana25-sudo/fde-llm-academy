"""Tests for module 09. Run:  uv run academy test 9

Whole agent conversations are scripted with ``FakeAnthropic`` + ``tool_use_message``: no network,
no key, no flakiness. Each scripted entry is "what Claude says on call #N".
"""

from __future__ import annotations

from typing import Any

import pytest
from pydantic import BaseModel, ConfigDict, Field

from academy.fakes import FakeAnthropic, text_message, tool_use_message


# --------------------------------------------------------------------------- test fixtures ----
class OrderArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")
    order_id: str = Field(description="Order id, e.g. A-1001")


class RefundArgs(BaseModel):
    order_id: str = Field(description="Order id, e.g. A-1001")
    amount: float = Field(gt=0, description="Amount in dollars")


class ArticleArgs(BaseModel):
    title: str = Field(description="Exact article title")
    limit: int = Field(default=3, description="Max results")


def tool_ids(message):
    """The ids of the tool_use blocks in a scripted reply."""
    return [b.id for b in message.content if b.type == "tool_use"]


class Spy:
    """A tool function that remembers how it was called."""

    def __init__(self, result: Any = "ok"):
        self.calls = []
        self.result = result

    def __call__(self, args):
        self.calls.append(args)
        if isinstance(self.result, Exception):
            raise self.result
        return self.result


def make_tools(ex, order=None, refund=None):
    order = order or Spy("A-1001: shipped")
    refund = refund or Spy("refunded")
    tools = [
        ex.Tool(
            "get_order",
            "Look up an order by id. Use it before answering any order question.",
            OrderArgs,
            order,
        ),
        ex.Tool(
            "issue_refund",
            "Refund an order. Irreversible: only after the customer asks.",
            RefundArgs,
            refund,
            writes=True,
        ),
    ]
    return tools, order, refund


# ---------------------------------------------------------------------------- exercise 1 ----
def test_schema_has_the_three_fields(ex):
    schema = ex.tool_schema_from_model("get_order", "Look up an order by id.", OrderArgs)
    assert set(schema) == {"name", "description", "input_schema"}
    assert schema["name"] == "get_order"
    assert schema["description"] == "Look up an order by id."
    assert schema["input_schema"]["type"] == "object"
    assert schema["input_schema"]["required"] == ["order_id"]
    assert (
        schema["input_schema"]["properties"]["order_id"]["description"] == "Order id, e.g. A-1001"
    )


def test_schema_drops_pydantic_titles(ex):
    schema = ex.tool_schema_from_model("get_order", "Look up an order by id.", OrderArgs)[
        "input_schema"
    ]
    assert "title" not in schema
    assert "title" not in schema["properties"]["order_id"]


def test_schema_keeps_a_property_that_is_named_title(ex):
    schema = ex.tool_schema_from_model("find_article", "Find an article by title.", ArticleArgs)
    props = schema["input_schema"]["properties"]
    assert "title" in props, "a FIELD called title is data, not noise: do not delete it"
    assert props["title"]["type"] == "string"
    assert schema["input_schema"]["required"] == ["title"]
    assert "title" not in props["title"], "but the title KEYWORD inside it should go"


def test_schema_requires_a_description(ex):
    with pytest.raises(ValueError):
        ex.tool_schema_from_model("get_order", "   ", OrderArgs)


# ---------------------------------------------------------------------------- exercise 2 ----
def test_lint_clean_tool(ex):
    tools, _, _ = make_tools(ex)
    assert ex.lint_tool(tools[0]) == []
    assert ex.lint_tool(tools[1]) == []


def test_lint_bad_name(ex):
    tool = ex.Tool("get order!", "Look up an order by its id number.", OrderArgs, Spy())
    problems = ex.lint_tool(tool)
    assert any("get order!" in p for p in problems)


def test_lint_vague_name(ex):
    tool = ex.Tool("run", "Look up an order by its id number.", OrderArgs, Spy())
    assert any("run" in p for p in ex.lint_tool(tool))


def test_lint_short_description(ex):
    tool = ex.Tool("get_order", "Gets order", OrderArgs, Spy())
    assert any("get_order" in p and "short" in p for p in ex.lint_tool(tool))


def test_lint_parameters_without_description(ex):
    class Loose(BaseModel):
        city: str
        days: int = Field(description="How many days")
        units: str = "metric"

    tool = ex.Tool("get_forecast", "Weather forecast for a city, up to 7 days ahead.", Loose, Spy())
    problems = ex.lint_tool(tool)
    assert any("'city'" in p for p in problems)
    assert any("'units'" in p for p in problems)
    assert not any("'days'" in p for p in problems)


def test_lint_write_tool_with_a_read_sounding_name(ex):
    tool = ex.Tool("get_refund", "Refund an order. Irreversible.", RefundArgs, Spy(), writes=True)
    assert any("get_refund" in p for p in ex.lint_tool(tool))
    read_only = ex.Tool(
        "get_refund_status", "Check the current status of a refund.", OrderArgs, Spy()
    )
    assert ex.lint_tool(read_only) == []


# ---------------------------------------------------------------------------- exercise 3 ----
def test_validate_args_returns_the_model(ex):
    args = ex.validate_args(RefundArgs, {"order_id": "A-1", "amount": 5})
    assert isinstance(args, RefundArgs)
    assert args.amount == 5.0


def test_validate_args_names_the_missing_field(ex):
    with pytest.raises(ex.ToolArgError) as caught:
        ex.validate_args(RefundArgs, {"order_id": "A-1"})
    assert str(caught.value).startswith("amount: "), "format is '<field>: <message>'"
    assert "required" in str(caught.value).lower()


def test_validate_args_lists_every_problem(ex):
    with pytest.raises(ex.ToolArgError) as caught:
        ex.validate_args(RefundArgs, {"amount": "lots"})
    message = str(caught.value)
    assert "order_id: " in message and "amount: " in message
    assert "; " in message


def test_validate_args_enforces_constraints(ex):
    with pytest.raises(ex.ToolArgError, match="amount"):
        ex.validate_args(RefundArgs, {"order_id": "A-1", "amount": -5})


def test_validate_args_rejects_extra_fields_when_the_model_forbids_them(ex):
    with pytest.raises(ex.ToolArgError, match="surprise"):
        ex.validate_args(OrderArgs, {"order_id": "A-1", "surprise": 1})


def test_validate_args_whole_value_wrong(ex):
    with pytest.raises(ex.ToolArgError, match="arguments"):
        ex.validate_args(OrderArgs, "not an object")


def test_validate_args_errors_are_value_errors(ex):
    with pytest.raises(ValueError):  # ToolArgError IS-A ValueError: easy to catch broadly
        ex.validate_args(OrderArgs, {})


# ---------------------------------------------------------------------------- exercise 4 ----
def test_gate_lets_reads_through_without_asking(ex):
    tools, _, _ = make_tools(ex)
    asked = []
    gate = ex.ApprovalGate(lambda name, args: asked.append(name) or False)
    assert gate.allows(tools[0], {"order_id": "A-1"}) is True
    assert asked == [], "read-only tools must not bother the human"


def test_gate_asks_for_writes_and_returns_the_answer(ex):
    tools, _, _ = make_tools(ex)
    seen = []

    def approver(name, args):
        seen.append((name, args))
        return True

    gate = ex.ApprovalGate(approver)
    assert gate.allows(tools[1], {"order_id": "A-1", "amount": 9.0}) is True
    assert seen == [("issue_refund", {"order_id": "A-1", "amount": 9.0})]
    assert ex.ApprovalGate(lambda n, a: False).allows(tools[1], {}) is False


def test_gate_fails_closed_when_the_approver_breaks(ex):
    tools, _, _ = make_tools(ex)

    def broken(name, args):
        raise RuntimeError("slack is down")

    assert ex.ApprovalGate(broken).allows(tools[1], {"order_id": "A-1"}) is False


def test_gate_logs_every_decision(ex):
    tools, _, _ = make_tools(ex)
    gate = ex.ApprovalGate(lambda n, a: False)
    gate.allows(tools[0], {"order_id": "A-1"})
    gate.allows(tools[1], {"order_id": "A-1", "amount": 2.0})
    assert gate.log == [
        ("get_order", {"order_id": "A-1"}, True),
        ("issue_refund", {"order_id": "A-1", "amount": 2.0}, False),
    ]


# ---------------------------------------------------------------------------- exercise 5 ----
def registry_of(tools):
    return {t.name: t for t in tools}


def test_execute_runs_a_tool_and_builds_the_result(ex):
    tools, order, _ = make_tools(ex)
    msg = tool_use_message(("get_order", {"order_id": "A-1001"}))
    results = ex.execute_tool_calls(msg.content, registry_of(tools))
    assert results == [
        {"type": "tool_result", "tool_use_id": tool_ids(msg)[0], "content": "A-1001: shipped"}
    ]
    assert "is_error" not in results[0], "leave is_error OUT on success"
    assert isinstance(order.calls[0], OrderArgs), "the tool receives the VALIDATED model"


def test_execute_ignores_non_tool_blocks(ex):
    tools, order, _ = make_tools(ex)
    msg = tool_use_message(("get_order", {"order_id": "A-1"}), text="Let me check.")
    results = ex.execute_tool_calls(msg.content, registry_of(tools))
    assert len(results) == 1
    assert len(order.calls) == 1


def test_execute_keeps_order_for_parallel_calls(ex):
    tools, _, _ = make_tools(ex, order=Spy("x"))
    msg = tool_use_message(
        ("get_order", {"order_id": "A-1"}),
        ("get_order", {"order_id": "A-2"}),
        ("get_order", {"order_id": "A-3"}),
    )
    results = ex.execute_tool_calls(msg.content, registry_of(tools))
    assert [r["tool_use_id"] for r in results] == tool_ids(msg)


def test_execute_non_string_results_become_json(ex):
    tools, _, _ = make_tools(ex, order=Spy({"status": "shipped", "items": [1, 2]}))
    msg = tool_use_message(("get_order", {"order_id": "A-1"}))
    (result,) = ex.execute_tool_calls(msg.content, registry_of(tools))
    assert result["content"] == '{"status": "shipped", "items": [1, 2]}'


def test_execute_unknown_tool_is_an_error_result(ex):
    tools, _, _ = make_tools(ex)
    msg = tool_use_message(("delete_everything", {}))
    (result,) = ex.execute_tool_calls(msg.content, registry_of(tools))
    assert result["is_error"] is True
    assert "delete_everything" in result["content"]
    assert "get_order" in result["content"], "tell Claude which tools DO exist"
    assert result["tool_use_id"] == tool_ids(msg)[0]


def test_execute_invalid_arguments_do_not_run_the_tool(ex):
    tools, order, _ = make_tools(ex)
    msg = tool_use_message(("get_order", {"order": "A-1"}))  # wrong key
    (result,) = ex.execute_tool_calls(msg.content, registry_of(tools))
    assert result["is_error"] is True
    assert "get_order" in result["content"] and "order_id" in result["content"]
    assert order.calls == []


def test_execute_tool_exceptions_become_error_results(ex):
    tools, _, _ = make_tools(ex, order=Spy(KeyError("A-9999")))
    msg = tool_use_message(("get_order", {"order_id": "A-9999"}))
    (result,) = ex.execute_tool_calls(msg.content, registry_of(tools))
    assert result["is_error"] is True
    assert "KeyError" in result["content"]


def test_execute_one_failure_does_not_stop_the_others(ex):
    failing = Spy(ValueError("boom"))
    ok = Spy("fine")
    tools = [
        ex.Tool(
            "get_order", "Look up an order by id. Use it for order questions.", OrderArgs, failing
        ),
        ex.Tool(
            "get_customer", "Look up a customer by order id for contact details.", OrderArgs, ok
        ),
    ]
    msg = tool_use_message(
        ("get_order", {"order_id": "A-1"}), ("get_customer", {"order_id": "A-1"})
    )
    results = ex.execute_tool_calls(msg.content, registry_of(tools))
    assert [r.get("is_error", False) for r in results] == [True, False]
    assert results[1]["content"] == "fine"


def test_execute_gate_denies_writes(ex):
    tools, _, refund = make_tools(ex)
    gate = ex.ApprovalGate(lambda name, args: False)
    msg = tool_use_message(("issue_refund", {"order_id": "A-1", "amount": 10}))
    (result,) = ex.execute_tool_calls(msg.content, registry_of(tools), gate=gate)
    assert result["is_error"] is True
    assert "Denied" in result["content"]
    assert refund.calls == [], "a denied write must never run"


def test_execute_gate_approves_writes_and_skips_reads(ex):
    tools, order, refund = make_tools(ex)
    asked = []
    gate = ex.ApprovalGate(lambda name, args: asked.append((name, args)) or True)
    msg = tool_use_message(
        ("get_order", {"order_id": "A-1"}), ("issue_refund", {"order_id": "A-1", "amount": 10})
    )
    results = ex.execute_tool_calls(msg.content, registry_of(tools), gate=gate)
    assert all("is_error" not in r for r in results)
    assert asked == [("issue_refund", {"order_id": "A-1", "amount": 10.0})]
    assert len(refund.calls) == 1 and len(order.calls) == 1


def test_execute_validates_before_asking_a_human(ex):
    tools, _, refund = make_tools(ex)
    asked = []
    gate = ex.ApprovalGate(lambda name, args: asked.append(name) or True)
    msg = tool_use_message(("issue_refund", {"order_id": "A-1", "amount": -1}))
    ex.execute_tool_calls(msg.content, registry_of(tools), gate=gate)
    assert asked == [], "do not interrupt a human with a request that is invalid anyway"
    assert refund.calls == []


# ---------------------------------------------------------------------------- exercise 6 ----
def test_agent_answers_without_tools(ex):
    tools, _, _ = make_tools(ex)
    client = FakeAnthropic([text_message("Hello!")])
    result = ex.run_agent(client, "Hi", tools)
    assert result.answer == "Hello!"
    assert result.stop == "done"
    assert result.steps == 1


def test_agent_sends_the_tool_schemas_and_no_system_by_default(ex):
    tools, _, _ = make_tools(ex)
    client = FakeAnthropic([text_message("ok")])
    ex.run_agent(client, "Hi", tools)
    call = client.calls[0]
    assert [t["name"] for t in call["tools"]] == ["get_order", "issue_refund"]
    assert call["tools"][0]["input_schema"]["type"] == "object"
    assert "system" not in call, "leave system out when there is none"
    assert "tool_choice" not in call, "forced tool_choice is rejected on current models"


def test_agent_passes_system_when_given(ex):
    tools, _, _ = make_tools(ex)
    client = FakeAnthropic([text_message("ok")])
    ex.run_agent(client, "Hi", tools, system="Be brief.")
    assert client.calls[0]["system"] == "Be brief."


def test_agent_one_tool_round_trip(ex):
    tools, order, _ = make_tools(ex)
    client = FakeAnthropic(
        [
            tool_use_message(("get_order", {"order_id": "A-1001"}), text="Checking."),
            text_message("Order A-1001 has shipped."),
        ]
    )
    result = ex.run_agent(client, "Where is A-1001?", tools)
    assert result.answer == "Order A-1001 has shipped."
    assert result.stop == "done"
    assert result.steps == 2
    assert len(order.calls) == 1

    second = client.calls[1]["messages"]
    assert [m["role"] for m in second] == ["user", "assistant", "user"]
    assistant_blocks = second[1]["content"]
    assert [b.type for b in assistant_blocks] == ["text", "tool_use"], "keep the WHOLE reply"
    (tool_result,) = second[2]["content"]
    assert tool_result["type"] == "tool_result"
    assert tool_result["tool_use_id"] == assistant_blocks[1].id


def test_agent_returns_all_results_of_a_parallel_turn_in_one_message(ex):
    tools, order, _ = make_tools(ex)
    client = FakeAnthropic(
        [
            tool_use_message(
                ("get_order", {"order_id": "A-1"}), ("get_order", {"order_id": "A-2"})
            ),
            text_message("Both shipped."),
        ]
    )
    result = ex.run_agent(client, "Check A-1 and A-2", tools)
    user_turns = [m for m in client.calls[1]["messages"] if m["role"] == "user"]
    assert len(user_turns) == 2, "the question, plus ONE message carrying every tool_result"
    assert len(user_turns[1]["content"]) == 2
    assert len(order.calls) == 2
    assert result.steps == 2


def test_agent_chains_several_steps(ex):
    tools, order, _ = make_tools(ex)
    client = FakeAnthropic(
        [
            tool_use_message(("get_order", {"order_id": "A-1"})),
            tool_use_message(("get_order", {"order_id": "A-2"})),
            text_message("Done."),
        ]
    )
    result = ex.run_agent(client, "Check both", tools)
    assert result.steps == 3 and result.stop == "done"
    assert len(order.calls) == 2
    assert len(result.messages) == 6  # user, (assistant, user) x 2, assistant


def test_agent_survives_a_failing_tool_and_lets_claude_recover(ex):
    tools, _, _ = make_tools(ex, order=Spy(KeyError("no such order")))
    client = FakeAnthropic(
        [
            tool_use_message(("get_order", {"order_id": "A-9999"})),
            text_message("I could not find that order."),
        ]
    )
    result = ex.run_agent(client, "Where is A-9999?", tools)
    assert result.answer == "I could not find that order."
    (tool_result,) = client.calls[1]["messages"][2]["content"]
    assert tool_result["is_error"] is True


def test_agent_stops_at_max_steps_without_running_the_last_tools(ex):
    tools, order, _ = make_tools(ex)
    looping = [tool_use_message(("get_order", {"order_id": f"A-{i}"})) for i in range(5)]
    client = FakeAnthropic(looping)
    result = ex.run_agent(client, "Loop forever", tools, max_steps=3)
    assert result.stop == "max_steps"
    assert result.answer is None
    assert result.steps == 3
    assert len(client.calls) == 3, "never exceed the step budget"
    assert len(order.calls) == 2, "the 3rd request could not be answered, so it is not executed"


def test_agent_max_steps_must_be_positive(ex):
    tools, _, _ = make_tools(ex)
    with pytest.raises(ValueError):
        ex.run_agent(FakeAnthropic([]), "x", tools, max_steps=0)


def test_agent_reports_refusals(ex):
    tools, _, _ = make_tools(ex)
    client = FakeAnthropic([text_message("I can't help with that.", stop_reason="refusal")])
    result = ex.run_agent(client, "Do something bad", tools)
    assert (result.stop, result.answer, result.steps) == ("refused", None, 1)


def test_agent_reports_truncation(ex):
    tools, _, _ = make_tools(ex)
    client = FakeAnthropic([text_message("The answer is", stop_reason="max_tokens")])
    result = ex.run_agent(client, "Write an essay", tools)
    assert result.stop == "truncated" and result.answer is None


def test_agent_unknown_stop_reason_is_loud(ex):
    tools, _, _ = make_tools(ex)
    weird = text_message("x")
    weird.stop_reason = "something_new"  # type: ignore[assignment]
    with pytest.raises(ValueError, match="something_new"):
        ex.run_agent(FakeAnthropic([weird]), "x", tools)


def test_agent_denied_write_goes_back_to_claude(ex):
    tools, _, refund = make_tools(ex)
    gate = ex.ApprovalGate(lambda name, args: False)
    client = FakeAnthropic(
        [
            tool_use_message(("issue_refund", {"order_id": "A-1", "amount": 49})),
            text_message("A human declined the refund, so I have not issued it."),
        ]
    )
    result = ex.run_agent(client, "Refund A-1", tools, gate=gate)
    assert result.stop == "done"
    assert refund.calls == []
    (tool_result,) = client.calls[1]["messages"][2]["content"]
    assert tool_result["is_error"] is True and "Denied" in tool_result["content"]
    assert gate.log == [("issue_refund", {"order_id": "A-1", "amount": 49.0}, False)]


def test_agent_unknown_tool_is_reported_back_not_raised(ex):
    tools, _, _ = make_tools(ex)
    client = FakeAnthropic(
        [tool_use_message(("drop_database", {})), text_message("I do not have that tool.")]
    )
    result = ex.run_agent(client, "x", tools)
    assert result.stop == "done"
    (tool_result,) = client.calls[1]["messages"][2]["content"]
    assert tool_result["is_error"] is True


# ---------------------------------------------------------------------------- exercise 7 ----
def test_idempotent_runs_once_per_distinct_arguments(ex):
    calls = []

    @ex.idempotent
    def refund(order_id, amount):
        calls.append((order_id, amount))
        return f"refunded {amount} on {order_id}"

    assert refund("A-1", 10) == "refunded 10 on A-1"
    assert refund("A-1", 10) == "refunded 10 on A-1"
    assert calls == [("A-1", 10)], "the second identical call must not repeat the side effect"
    refund("A-1", 11)
    refund("A-2", 10)
    assert len(calls) == 3


def test_idempotent_keyword_order_does_not_matter(ex):
    calls = []

    @ex.idempotent
    def refund(order_id, amount):
        calls.append(1)

    refund(order_id="A-1", amount=5)
    refund(amount=5, order_id="A-1")
    assert len(calls) == 1


def test_idempotent_works_with_pydantic_arguments(ex):
    calls = []

    @ex.idempotent
    def refund(args):
        calls.append(args)
        return "done"

    refund(RefundArgs(order_id="A-1", amount=5))
    refund(RefundArgs(order_id="A-1", amount=5))
    refund(RefundArgs(order_id="A-1", amount=6))
    assert len(calls) == 2


def test_idempotent_does_not_remember_failures(ex):
    attempts = []

    @ex.idempotent
    def flaky(order_id):
        attempts.append(order_id)
        if len(attempts) == 1:
            raise ConnectionError("network blip")
        return "ok"

    with pytest.raises(ConnectionError):
        flaky("A-1")
    assert flaky("A-1") == "ok", "a failed attempt may be retried"
    assert flaky("A-1") == "ok"
    assert len(attempts) == 2


def test_idempotent_keeps_function_metadata(ex):
    @ex.idempotent
    def refund(order_id):
        """Refund an order."""

    assert refund.__name__ == "refund"
    assert refund.__doc__ == "Refund an order."
