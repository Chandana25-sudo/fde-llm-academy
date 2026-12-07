"""Tests for module 07. Run:  uv run academy test 7

No network, no API key, no cost: the code under test talks to ``FakeAnthropic`` (see
src/academy/fakes.py). That is not a shortcut -- it is how real LLM code is unit-tested.
"""

from __future__ import annotations

import anthropic
import httpx2
import pytest
from anthropic.types import Message, TextBlock, ThinkingBlock, Usage

from academy.fakes import FakeAnthropic, api_error, text_message, tool_use_message


# ---------------------------------------------------------------------------- exercise 1 ----
def test_extract_text_single_block(ex):
    assert ex.extract_text(text_message("Paris.")) == "Paris."


def test_extract_text_skips_thinking_and_tool_blocks(ex):
    msg = Message(
        id="msg_1",
        type="message",
        role="assistant",
        model="m",
        content=[
            ThinkingBlock(type="thinking", thinking="hmm...", signature="sig"),
            TextBlock(type="text", text="Hello ", citations=None),
            TextBlock(type="text", text="world", citations=None),
        ],
        stop_reason="end_turn",
        stop_sequence=None,
        usage=Usage(input_tokens=1, output_tokens=1),
    )
    assert ex.extract_text(msg) == "Hello world"


def test_extract_text_when_there_is_no_text(ex):
    # A pure tool_use reply has no text block at all. That is "", not an IndexError.
    assert ex.extract_text(tool_use_message(("get_weather", {"city": "Paris"}))) == ""


# ---------------------------------------------------------------------------- exercise 2 ----
@pytest.mark.parametrize(
    ("stop_reason", "expected"),
    [
        ("end_turn", "done"),
        ("stop_sequence", "done"),
        ("max_tokens", "raise_max_tokens"),
        ("tool_use", "run_tools"),
        ("pause_turn", "resume"),
        ("refusal", "refused"),
    ],
)
def test_next_action(ex, stop_reason, expected):
    assert ex.next_action(text_message("x", stop_reason=stop_reason)) == expected


def test_next_action_unknown_is_loud(ex):
    msg = text_message("x")
    msg.stop_reason = "something_new"  # type: ignore[assignment]
    with pytest.raises(ValueError, match="something_new"):
        ex.next_action(msg)


# ---------------------------------------------------------------------------- exercise 3 ----
def test_ask_returns_text_and_sends_one_user_message(ex):
    client = FakeAnthropic(["Paris."])
    assert ex.ask(client, "Capital of France?") == "Paris."
    call = client.calls[0]
    assert call["messages"] == [{"role": "user", "content": "Capital of France?"}]
    assert call["max_tokens"] == 1024


def test_ask_omits_system_when_none(ex):
    client = FakeAnthropic(["ok"])
    ex.ask(client, "hi")
    assert "system" not in client.calls[0], "do not send system=None; leave the key out"


def test_ask_sends_system_when_given(ex):
    client = FakeAnthropic(["ok"])
    ex.ask(client, "hi", system="Be brief.", model="claude-haiku-5-5", max_tokens=50)
    call = client.calls[0]
    assert call["system"] == "Be brief."
    assert call["model"] == "claude-haiku-5-5"
    assert call["max_tokens"] == 50


# ---------------------------------------------------------------------------- exercise 4 ----
def test_conversation_resends_the_whole_history(ex):
    client = FakeAnthropic(["Hi Priya!", "Your name is Priya."])
    chat = ex.Conversation(client)
    assert chat.say("I'm Priya") == "Hi Priya!"
    assert chat.say("What's my name?") == "Your name is Priya."

    first, second = client.calls
    assert [m["role"] for m in first["messages"]] == ["user"]
    assert [m["role"] for m in second["messages"]] == ["user", "assistant", "user"]
    assert second["messages"][1]["content"] == "Hi Priya!"
    assert second["messages"][2]["content"] == "What's my name?"


def test_conversation_passes_system_prompt_every_turn(ex):
    client = FakeAnthropic(["a", "b"])
    chat = ex.Conversation(client, system="You are terse.")
    chat.say("one")
    chat.say("two")
    assert all(call["system"] == "You are terse." for call in client.calls)


def test_conversation_rolls_back_the_user_message_on_error(ex):
    client = FakeAnthropic([api_error(400, "bad"), "recovered"])
    chat = ex.Conversation(client)
    with pytest.raises(anthropic.BadRequestError):
        chat.say("this one fails")
    assert chat.messages == [], "a failed turn must not leave a dangling user message"
    assert chat.say("try again") == "recovered"
    assert [m["role"] for m in client.calls[1]["messages"]] == ["user"]


def test_conversation_reset(ex):
    chat = ex.Conversation(FakeAnthropic(["a"]))
    chat.say("one")
    chat.reset()
    assert chat.messages == []


# ---------------------------------------------------------------------------- exercise 5 ----
def test_cost_input_and_output(ex):
    usage = Usage(input_tokens=1_000_000, output_tokens=1_000_000)
    assert ex.cost_usd(usage, ex.OPUS_5_5) == pytest.approx(4.0 + 20.0)
    assert ex.cost_usd(usage, ex.HAIKU_5_5) == pytest.approx(0.10 + 0.50)


def test_cost_small_realistic_call(ex):
    usage = Usage(input_tokens=2_000, output_tokens=500)
    # 2000 * $4/M + 500 * $20/M = 0.008 + 0.010
    assert ex.cost_usd(usage, ex.OPUS_5_5) == pytest.approx(0.018)


def test_cost_cache_tokens_are_priced_differently(ex):
    usage = Usage(
        input_tokens=0,
        output_tokens=0,
        cache_read_input_tokens=1_000_000,
        cache_creation_input_tokens=1_000_000,
    )
    # read = 10% of $4, write = 125% of $4
    assert ex.cost_usd(usage, ex.OPUS_5_5) == pytest.approx(0.4 + 5.0)


def test_cost_treats_missing_cache_fields_as_zero(ex):
    usage = Usage(input_tokens=1_000_000, output_tokens=0)  # cache fields default to None
    assert ex.cost_usd(usage, ex.SONNET_5_5) == pytest.approx(2.0)


# ---------------------------------------------------------------------------- exercise 6 ----
def test_stream_text_collects_and_reports_chunks(ex):
    client = FakeAnthropic(["The capital of France is Paris."])
    seen: list[str] = []
    full = ex.stream_text(client, "Capital of France?", seen.append)
    assert full == "The capital of France is Paris."
    assert len(seen) > 1, "on_chunk should be called once per piece, not once with everything"
    assert "".join(seen) == full


def test_stream_text_without_callback(ex):
    client = FakeAnthropic(["short"])
    assert ex.stream_text(client, "hi") == "short"
    assert client.calls[0]["messages"] == [{"role": "user", "content": "hi"}]


# ---------------------------------------------------------------------------- exercise 7 ----
@pytest.mark.parametrize(
    ("status", "expected"),
    [
        (429, "rate_limited"),
        (401, "bad_credentials"),
        (403, "not_allowed"),
        (404, "not_found"),
        (400, "bad_request"),
        (500, "server_busy"),
        (529, "server_busy"),
        (422, "api_error_422"),
    ],
)
def test_classify_status_errors(ex, status, expected):
    assert ex.classify_error(api_error(status)) == expected


def test_classify_connection_errors(ex):
    request = httpx2.Request("POST", "https://api.example.test/v1/messages")
    assert ex.classify_error(anthropic.APIConnectionError(request=request)) == "network"
    # APITimeoutError IS-A APIConnectionError, so it has to be checked first.
    assert ex.classify_error(anthropic.APITimeoutError(request=request)) == "timeout"


def test_classify_reraises_non_api_errors(ex):
    with pytest.raises(KeyError):
        ex.classify_error(KeyError("a bug in OUR code"))
