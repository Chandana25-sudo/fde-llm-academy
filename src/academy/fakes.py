"""Test doubles for the Claude API: no network, no API key, no cost.

Why this exists: LLM code is still just code, and code needs tests. A real API call is slow,
costs money, and gives a *different answer every run* -- the opposite of a unit test. So we test
the code AROUND the model against a stand-in, and keep a small, separate set of evals for the
model's behaviour itself (module 11).

Two levels of fidelity -- use the cheapest one that proves what you need:

1. ``FakeAnthropic``  -- a tiny object with the same *shape* as the SDK client
   (``client.messages.create / .stream / .parse / .count_tokens``). Fast and simple. Use it to test
   YOUR logic: agent loops, prompt building, retries, parsing.

2. ``mock_api()``    -- the REAL ``anthropic.Anthropic`` client with its HTTP layer replaced by a
   scripted transport. Use it to test what actually goes over the wire and how the real SDK reacts
   to a 429, a 400, a 500, or an SSE stream.

TS analogy: (1) is ``vi.fn()`` / a hand-written mock object; (2) is ``msw`` (mock service worker).
"""

from __future__ import annotations

import copy
import itertools
import json
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field
from types import SimpleNamespace
from typing import Any, TypeAlias

import anthropic
import httpx2
from anthropic import Anthropic, DefaultHttpxClient
from anthropic.types import (
    Message,
    ParsedMessage,
    ParsedTextBlock,
    StopReason,
    TextBlock,
    ToolUseBlock,
    Usage,
)
from pydantic import BaseModel

from academy.config import MODEL

_ids = itertools.count(1)

# Sampling parameters were removed from current Claude models (sending them is a 400).
REMOVED_PARAMS = ("temperature", "top_p", "top_k")


# =====================================================================================
# Message builders -- real SDK objects, so your code sees exactly what it would in prod
# =====================================================================================
def text_message(
    text: str,
    *,
    stop_reason: StopReason = "end_turn",
    input_tokens: int = 25,
    output_tokens: int = 12,
    cache_read_tokens: int = 0,
    cache_write_tokens: int = 0,
    model: str = MODEL,
) -> Message:
    """A normal assistant reply containing one text block."""
    return Message(
        id=f"msg_fake_{next(_ids)}",
        type="message",
        role="assistant",
        model=model,
        content=[TextBlock(type="text", text=text, citations=None)],
        stop_reason=stop_reason,
        stop_sequence=None,
        usage=Usage(
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            cache_read_input_tokens=cache_read_tokens,
            cache_creation_input_tokens=cache_write_tokens,
        ),
    )


def tool_use_message(
    *calls: tuple[str, dict[str, Any]],
    text: str | None = None,
    input_tokens: int = 40,
    output_tokens: int = 30,
    model: str = MODEL,
) -> Message:
    """An assistant reply asking you to run one or more tools (``stop_reason == "tool_use"``).

    >>> msg = tool_use_message(("get_weather", {"city": "Paris"}))
    >>> msg.content[0].name
    'get_weather'
    """
    blocks: list[Any] = []
    if text:
        blocks.append(TextBlock(type="text", text=text, citations=None))
    for name, args in calls:
        blocks.append(
            ToolUseBlock(type="tool_use", id=f"toolu_fake_{next(_ids)}", name=name, input=args)
        )
    return Message(
        id=f"msg_fake_{next(_ids)}",
        type="message",
        role="assistant",
        model=model,
        content=blocks,
        stop_reason="tool_use",
        stop_sequence=None,
        usage=Usage(input_tokens=input_tokens, output_tokens=output_tokens),
    )


_STATUS_TO_ERROR: dict[int, type[anthropic.APIStatusError]] = {
    400: anthropic.BadRequestError,
    401: anthropic.AuthenticationError,
    403: anthropic.PermissionDeniedError,
    404: anthropic.NotFoundError,
    409: anthropic.ConflictError,
    422: anthropic.UnprocessableEntityError,
    429: anthropic.RateLimitError,
    529: anthropic.OverloadedError,
}
_ERROR_TYPE_NAMES = {
    400: "invalid_request_error",
    401: "authentication_error",
    403: "permission_error",
    404: "not_found_error",
    409: "conflict_error",
    422: "invalid_request_error",
    429: "rate_limit_error",
    500: "api_error",
    529: "overloaded_error",
}


def api_error(status: int, message: str = "error") -> anthropic.APIStatusError:
    """Build the exact exception class the SDK would raise for this HTTP status.

    >>> isinstance(api_error(429), anthropic.RateLimitError)
    True
    """
    cls = _STATUS_TO_ERROR.get(status) or (
        anthropic.InternalServerError if status >= 500 else anthropic.APIStatusError
    )
    type_name = _ERROR_TYPE_NAMES.get(status, "api_error")
    body = {"type": "error", "error": {"type": type_name, "message": message}}
    request = httpx2.Request("POST", "https://api.example.test/v1/messages")
    response = httpx2.Response(status, request=request, json=body)
    return cls(message, response=response, body=body)


# =====================================================================================
# Level 1: FakeAnthropic -- same shape as the SDK client, zero HTTP
# =====================================================================================
# What a script entry may be:
#   Message           -> returned as-is
#   str               -> wrapped with text_message()
#   BaseException     -> raised (use api_error(429) to simulate API failures)
#   callable(kwargs)  -> called with the request kwargs; returns/raises any of the above
#   BaseModel / dict  -> for messages.parse(): the structured output to return
Scripted: TypeAlias = (
    "Message | str | BaseException | BaseModel | dict[str, Any] | Callable[[dict[str, Any]], Any]"
)


def _snapshot(kwargs: dict[str, Any]) -> dict[str, Any]:
    """Record a request WITHOUT sharing mutable lists with the caller.

    Agent loops keep appending to the same ``messages`` list. Without a copy, every recorded
    call would show the final history instead of what was sent at the time.
    """
    try:
        return copy.deepcopy(kwargs)
    except Exception:  # pragma: no cover - exotic un-copyable objects
        return dict(kwargs)


class FakeStream:
    """Mimics ``client.messages.stream(...)`` (the context manager and its helpers)."""

    def __init__(self, message: Message, chunk_size: int = 6) -> None:
        self._message = message
        self._chunk_size = chunk_size

    def __enter__(self) -> FakeStream:
        return self

    def __exit__(self, *exc: object) -> bool:
        return False

    @property
    def text_stream(self) -> Iterator[str]:
        text = "".join(b.text for b in self._message.content if b.type == "text")
        for i in range(0, len(text), self._chunk_size):
            yield text[i : i + self._chunk_size]

    def __iter__(self) -> Iterator[Any]:
        """Raw events, shaped like the real ones (``content_block_delta`` / ``text_delta``)."""
        for piece in self.text_stream:
            yield SimpleNamespace(
                type="content_block_delta",
                index=0,
                delta=SimpleNamespace(type="text_delta", text=piece),
            )
        yield SimpleNamespace(type="message_stop")

    def get_final_message(self) -> Message:
        return self._message

    def get_final_text(self) -> str:
        return "".join(b.text for b in self._message.content if b.type == "text")

    def until_done(self) -> None:
        return None


class FakeMessages:
    """Stand-in for ``client.messages``. Records every call in ``.calls``."""

    def __init__(self, script: Sequence[Scripted]) -> None:
        self._script: list[Scripted] = list(script)
        self.calls: list[dict[str, Any]] = []

    # -- internals ------------------------------------------------------------------
    def _check_request(self, kwargs: dict[str, Any]) -> None:
        for name in REMOVED_PARAMS:
            if name in kwargs:
                raise api_error(
                    400,
                    f"{name}: sampling parameters are not supported on current Claude models. "
                    "Remove it; steer behaviour with the prompt, output_config.effort, or "
                    "structured outputs.",
                )

    def _next(self, kwargs: dict[str, Any]) -> Any:
        self._check_request(kwargs)
        self.calls.append(_snapshot(kwargs))
        if not self._script:
            raise AssertionError(
                f"FakeAnthropic script exhausted: call #{len(self.calls)} had no scripted reply. "
                "Add another entry to the script (or your code made more calls than expected)."
            )
        item = self._script.pop(0)
        if callable(item) and not isinstance(item, (BaseException, BaseModel)):
            item = item(kwargs)
        if isinstance(item, BaseException):
            raise item
        return item

    # -- the SDK surface -----------------------------------------------------------
    def create(self, *, model: str, max_tokens: int, messages: Any, **kwargs: Any) -> Message:
        item = self._next(
            {"model": model, "max_tokens": max_tokens, "messages": messages, **kwargs}
        )
        if isinstance(item, str):
            return text_message(item, model=model)
        if isinstance(item, Message):
            return item
        raise TypeError(f"create() script entries must be Message/str/exception, got {type(item)}")

    def stream(self, *, model: str, max_tokens: int, messages: Any, **kwargs: Any) -> FakeStream:
        item = self._next(
            {"model": model, "max_tokens": max_tokens, "messages": messages, **kwargs}
        )
        if isinstance(item, str):
            item = text_message(item, model=model)
        if not isinstance(item, Message):
            raise TypeError(f"stream() script entries must be Message/str, got {type(item)}")
        return FakeStream(item)

    def parse(
        self,
        *,
        model: str,
        max_tokens: int,
        messages: Any,
        output_format: type[BaseModel],
        **kwargs: Any,
    ) -> ParsedMessage[Any]:
        """Structured outputs: script entries may be a model instance, dict, or JSON string."""
        item = self._next(
            {
                "model": model,
                "max_tokens": max_tokens,
                "messages": messages,
                "output_format": output_format,
                **kwargs,
            }
        )
        if isinstance(item, Message):
            item = "".join(b.text for b in item.content if b.type == "text")
        if isinstance(item, str):
            parsed = output_format.model_validate_json(item)
        elif isinstance(item, dict):
            parsed = output_format.model_validate(item)
        elif isinstance(item, BaseModel):
            parsed = output_format.model_validate(item.model_dump())
        else:
            raise TypeError(f"parse() script entries must be model/dict/str, got {type(item)}")
        return ParsedMessage[Any](
            id=f"msg_fake_{next(_ids)}",
            type="message",
            role="assistant",
            model=model,
            stop_reason="end_turn",
            stop_sequence=None,
            content=[
                ParsedTextBlock[Any](
                    type="text",
                    text=parsed.model_dump_json(),
                    citations=None,
                    parsed_output=parsed,
                )
            ],
            usage=Usage(input_tokens=30, output_tokens=20),
        )

    def count_tokens(self, *, model: str, messages: Any, **kwargs: Any) -> SimpleNamespace:
        """Deterministic rough estimate (about 4 characters per token)."""
        self.calls.append(_snapshot({"model": model, "messages": messages, **kwargs}))
        payload = json.dumps({"messages": messages, "system": kwargs.get("system")}, default=str)
        return SimpleNamespace(input_tokens=max(1, len(payload) // 4))


class FakeAnthropic:
    """Drop-in stand-in for ``anthropic.Anthropic`` in tests and offline lessons.

    >>> client = FakeAnthropic(["Paris."])
    >>> reply = client.messages.create(
    ...     model="m", max_tokens=100, messages=[{"role": "user", "content": "Capital of France?"}]
    ... )
    >>> reply.content[0].text
    'Paris.'
    >>> client.calls[0]["messages"][0]["content"]
    'Capital of France?'
    """

    def __init__(self, script: Sequence[Scripted] = ()) -> None:
        self.messages = FakeMessages(script)

    @property
    def calls(self) -> list[dict[str, Any]]:
        """Every request the code under test made, in order."""
        return self.messages.calls

    def with_options(self, **_: Any) -> FakeAnthropic:
        return self


# =====================================================================================
# Level 2: mock_api -- the REAL SDK client over a scripted HTTP transport
# =====================================================================================
def message_json(
    text: str = "Hello from the mock API.",
    *,
    stop_reason: str = "end_turn",
    content: list[dict[str, Any]] | None = None,
    input_tokens: int = 12,
    output_tokens: int = 7,
    model: str = MODEL,
) -> dict[str, Any]:
    """The JSON body of a Messages API response (what's on the wire)."""
    return {
        "id": f"msg_mock_{next(_ids)}",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": content if content is not None else [{"type": "text", "text": text}],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": input_tokens, "output_tokens": output_tokens},
    }


def tool_use_json(
    name: str, args: dict[str, Any], *, tool_id: str = "toolu_mock_1"
) -> dict[str, Any]:
    """Wire-format response where the model asks you to call a tool."""
    return message_json(
        stop_reason="tool_use",
        content=[{"type": "tool_use", "id": tool_id, "name": name, "input": args}],
    )


def error_response(
    status: int, message: str = "error", *, retry_after: str | None = None
) -> httpx2.Response:
    """A non-2xx response exactly shaped like the API's error envelope."""
    body = {
        "type": "error",
        "error": {"type": _ERROR_TYPE_NAMES.get(status, "api_error"), "message": message},
    }
    headers = {"retry-after": retry_after} if retry_after else {}
    return httpx2.Response(status, json=body, headers=headers)


def _sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def sse_response(
    chunks: Sequence[str],
    *,
    stop_reason: str = "end_turn",
    input_tokens: int = 9,
    model: str = MODEL,
) -> httpx2.Response:
    """A streaming (Server-Sent Events) response that emits ``chunks`` as text deltas."""
    start = message_json(content=[], input_tokens=input_tokens, output_tokens=1, model=model)
    events = [
        _sse("message_start", {"type": "message_start", "message": start}),
        _sse(
            "content_block_start",
            {
                "type": "content_block_start",
                "index": 0,
                "content_block": {"type": "text", "text": ""},
            },
        ),
    ]
    for piece in chunks:
        events.append(
            _sse(
                "content_block_delta",
                {
                    "type": "content_block_delta",
                    "index": 0,
                    "delta": {"type": "text_delta", "text": piece},
                },
            )
        )
    events += [
        _sse("content_block_stop", {"type": "content_block_stop", "index": 0}),
        _sse(
            "message_delta",
            {
                "type": "message_delta",
                "delta": {"stop_reason": stop_reason, "stop_sequence": None},
                "usage": {"output_tokens": max(1, sum(len(c) for c in chunks) // 4)},
            },
        ),
        _sse("message_stop", {"type": "message_stop"}),
    ]
    return httpx2.Response(
        200, content="".join(events).encode(), headers={"content-type": "text/event-stream"}
    )


MockItem: TypeAlias = (
    "dict[str, Any] | Message | httpx2.Response | Callable[[httpx2.Request], httpx2.Response]"
)


@dataclass
class MockAPI:
    """A REAL ``anthropic.Anthropic`` client plus a log of what it sent."""

    client: Anthropic
    requests: list[dict[str, Any]] = field(default_factory=list)  # parsed JSON bodies, in order
    raw_requests: list[httpx2.Request] = field(default_factory=list)


def mock_api(*responses: MockItem, max_retries: int = 0) -> MockAPI:
    """Build a real SDK client whose HTTP layer answers from ``responses``, one per request.

    Each response may be a JSON dict (sent as 200), an SDK ``Message``, a ready-made
    ``httpx2.Response`` (use ``error_response`` / ``sse_response``), or a function
    ``(request) -> Response`` for dynamic behaviour.

    ``max_retries=0`` keeps error tests instant (the real SDK would otherwise retry 429/5xx with
    backoff). Pass ``max_retries=2`` to watch the SDK's built-in retries work.

    >>> api = mock_api(message_json("Pong"))
    >>> reply = api.client.messages.create(
    ...     model="m", max_tokens=10, messages=[{"role": "user", "content": "Ping"}]
    ... )
    >>> reply.content[0].text, api.requests[0]["messages"][0]["content"]
    ('Pong', 'Ping')
    """
    queue = list(responses)
    api = MockAPI(client=None)  # type: ignore[arg-type]  # filled in just below

    def handler(request: httpx2.Request) -> httpx2.Response:
        try:
            body = json.loads(request.content) if request.content else {}
        except json.JSONDecodeError:  # pragma: no cover
            body = {"_raw": request.content.decode(errors="replace")}
        api.requests.append(body)
        api.raw_requests.append(request)
        if not queue:
            return error_response(500, "mock_api script exhausted: more requests than responses")
        item = queue.pop(0)
        if isinstance(item, httpx2.Response):
            return item
        if isinstance(item, Message):
            return httpx2.Response(200, json=item.model_dump(mode="json", exclude_none=True))
        if isinstance(item, dict):
            return httpx2.Response(200, json=item)
        return item(request)

    api.client = Anthropic(
        api_key="sk-ant-test-not-a-real-key",
        base_url="https://api.example.test",  # never contacted
        max_retries=max_retries,
        http_client=DefaultHttpxClient(transport=httpx2.MockTransport(handler)),
    )
    return api
