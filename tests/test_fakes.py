"""The fake Claude client is what every exercise test relies on, so it gets tests of its own."""

from __future__ import annotations

import anthropic
import pytest
from anthropic.types import MessageParam

from academy.fakes import (
    FakeAnthropic,
    api_error,
    error_response,
    message_json,
    mock_api,
    text_message,
    tool_use_message,
)
from academy.llm import text_of

MSG: list[MessageParam] = [{"role": "user", "content": "hi"}]


def test_script_is_replayed_in_order_and_calls_are_recorded():
    client = FakeAnthropic(["one", "two"])
    assert text_of(client.messages.create(model="m", max_tokens=10, messages=MSG)) == "one"
    assert text_of(client.messages.create(model="m", max_tokens=10, messages=MSG)) == "two"
    assert len(client.calls) == 2


def test_running_out_of_script_is_a_loud_error():
    client = FakeAnthropic(["only one"])
    client.messages.create(model="m", max_tokens=10, messages=MSG)
    with pytest.raises(AssertionError, match="script exhausted"):
        client.messages.create(model="m", max_tokens=10, messages=MSG)


def test_recorded_calls_do_not_share_the_callers_mutable_list():
    client = FakeAnthropic(["a", "b"])
    history = [{"role": "user", "content": "1"}]
    client.messages.create(model="m", max_tokens=10, messages=history)
    history.append({"role": "assistant", "content": "a"})
    client.messages.create(model="m", max_tokens=10, messages=history)
    assert len(client.calls[0]["messages"]) == 1
    assert len(client.calls[1]["messages"]) == 2


@pytest.mark.parametrize("param", ["temperature", "top_p", "top_k"])
def test_removed_sampling_parameters_fail_like_the_real_api(param):
    client = FakeAnthropic(["x"])
    with pytest.raises(anthropic.BadRequestError):
        client.messages.create(model="m", max_tokens=10, messages=MSG, **{param: 0.5})


def test_exceptions_in_the_script_are_raised():
    client = FakeAnthropic([api_error(429, "slow down"), "ok"])
    with pytest.raises(anthropic.RateLimitError):
        client.messages.create(model="m", max_tokens=10, messages=MSG)
    assert text_of(client.messages.create(model="m", max_tokens=10, messages=MSG)) == "ok"


def test_tool_use_message_shape():
    msg = tool_use_message(("get_weather", {"city": "Paris"}), text="Checking.")
    assert msg.stop_reason == "tool_use"
    assert [b.type for b in msg.content] == ["text", "tool_use"]
    block = msg.content[1]
    assert block.type == "tool_use"
    assert block.input == {"city": "Paris"}


def test_stream_yields_pieces_and_final_message():
    client = FakeAnthropic([text_message("The capital is Paris.")])
    with client.messages.stream(model="m", max_tokens=10, messages=MSG) as stream:
        pieces = list(stream.text_stream)
        final = stream.get_final_message()
    assert len(pieces) > 1 and "".join(pieces) == "The capital is Paris."
    assert final.stop_reason == "end_turn"


@pytest.mark.parametrize(
    ("status", "cls"),
    [
        (400, anthropic.BadRequestError),
        (401, anthropic.AuthenticationError),
        (404, anthropic.NotFoundError),
        (429, anthropic.RateLimitError),
        (500, anthropic.InternalServerError),
        (529, anthropic.OverloadedError),
    ],
)
def test_api_error_builds_the_right_exception_class(status, cls):
    assert isinstance(api_error(status), cls)


def test_mock_api_runs_the_real_sdk_including_its_retries():
    api = mock_api(
        error_response(429, "slow", retry_after="0"), message_json("pong"), max_retries=2
    )
    reply = api.client.messages.create(model="m", max_tokens=10, messages=MSG)
    assert text_of(reply) == "pong"
    assert len(api.requests) == 2  # one failed attempt + one success


def test_mock_api_does_not_retry_a_400():
    api = mock_api(error_response(400, "bad"), max_retries=2)
    with pytest.raises(anthropic.BadRequestError):
        api.client.messages.create(model="m", max_tokens=10, messages=MSG)
    assert len(api.requests) == 1
