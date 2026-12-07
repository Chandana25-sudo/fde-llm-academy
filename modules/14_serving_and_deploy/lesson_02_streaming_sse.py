"""Lesson 2 -- streaming with Server-Sent Events, and what to do when a stream fails halfway.

    uv run python modules/14_serving_and_deploy/lesson_02_streaming_sse.py

SSE is plain HTTP: a response that never finishes, made of blocks like
    event: delta
    data: {"text": "Par"}
separated by a blank line. Browsers have a built-in `EventSource` for it; any HTTP client can read it.
"""

import json
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

import anthropic
from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from fastapi.sse import EventSourceResponse, ServerSentEvent
from fastapi.testclient import TestClient

from academy import config
from academy.fakes import api_error, text_message
from academy.runner import header, lesson_client, note, run, show, step

# One scripted reply per call: /native and /by-hand each open their own stream.
CANNED = [
    text_message("Paris is the capital of France.", input_tokens=14, output_tokens=8),
    text_message("Paris is the capital of France.", input_tokens=14, output_tokens=8),
]


def stream_pieces(client: Any) -> Iterator[str]:
    with client.messages.stream(
        model=config.MODEL,
        max_tokens=256,
        messages=[{"role": "user", "content": "Capital of France?"}],
    ) as stream:
        yield from stream.text_stream


class _DyingStream:
    """Stands in for a connection that drops after two pieces (a real thing that happens)."""

    def __enter__(self) -> "_DyingStream":
        return self

    def __exit__(self, *exc: object) -> bool:
        return False

    @property
    def text_stream(self) -> Iterator[str]:
        yield "Par"
        yield "is is"
        raise api_error(529, "Overloaded")


DYING = SimpleNamespace(messages=SimpleNamespace(stream=lambda **_: _DyingStream()))


def build_app(client: Any) -> FastAPI:
    app = FastAPI()

    @app.get("/native", response_class=EventSourceResponse)  # FastAPI frames the events for you
    def native() -> Iterator[ServerSentEvent]:
        for piece in stream_pieces(client):
            yield ServerSentEvent(event="delta", data={"text": piece})

    @app.get("/by-hand")  # the same thing with plain Starlette: YOU write the framing
    def by_hand() -> StreamingResponse:
        def frames() -> Iterator[str]:
            for piece in stream_pieces(client):
                yield f"event: delta\ndata: {json.dumps({'text': piece})}\n\n"

        return StreamingResponse(frames(), media_type="text/event-stream")

    @app.get("/naive-failure", response_class=EventSourceResponse)
    def naive_failure() -> Iterator[ServerSentEvent]:
        for piece in stream_pieces(DYING):  # the exception just escapes the generator
            yield ServerSentEvent(event="delta", data={"text": piece})

    @app.get("/guarded-failure", response_class=EventSourceResponse)
    def guarded_failure() -> Iterator[ServerSentEvent]:
        try:
            for piece in stream_pieces(DYING):
                yield ServerSentEvent(event="delta", data={"text": piece})
        except anthropic.APIError:
            yield ServerSentEvent(event="error", data={"code": "upstream_unavailable"})

    return app


def main() -> None:
    header("Lesson 2 - Streaming (SSE)", "One long response, delivered a piece at a time.")
    http = TestClient(build_app(lesson_client(CANNED)), raise_server_exceptions=False)

    step("FastAPI's native SSE support: yield ServerSentEvent objects")
    response = http.get("/native")
    print(response.text)
    show("headers", dict(response.headers))
    note(
        "cache-control: no-cache and x-accel-buffering: no stop proxies from holding the stream back."
    )

    step("The same wire format, hand-written with StreamingResponse")
    by_hand = http.get("/by-hand")
    print(by_hand.text)
    show("headers", dict(by_hand.headers))
    note(
        "Identical bytes, but no anti-buffering headers: behind nginx the pieces may arrive in one lump."
    )

    step("A stream that dies halfway, handled badly: the status is already 200")
    naive = http.get("/naive-failure")
    show("status", naive.status_code)
    show("body the caller received", naive.text)
    note("200 OK and a truncated answer. The caller cannot tell 'finished' from 'broke'.")

    step("The fix: catch the typed error and say so INSIDE the stream")
    guarded = http.get("/guarded-failure")
    print(guarded.text)
    note("The status line is sent before the first word, so an error event is all you have left.")
    note("Exercise 5 (stream_events) does exactly this, with map_anthropic_error for the code.")


if __name__ == "__main__":
    run(main)
