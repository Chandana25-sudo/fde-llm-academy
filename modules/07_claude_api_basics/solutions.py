"""Module 07 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare.

Every function takes the ``client`` as an argument instead of creating one. That is the single
most useful habit in this module: the tests hand in a FakeAnthropic, your lessons hand in the real
client, and the function cannot tell the difference.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import anthropic
from anthropic.types import Message

from academy.config import MODEL


# --------------------------------------------------------------------------- exercise 1 ----
def extract_text(message: Message) -> str:
    """Join the text of every ``text`` block; ignore thinking, tool_use and everything else."""
    return "".join(block.text for block in message.content if block.type == "text")


# --------------------------------------------------------------------------- exercise 2 ----
def next_action(message: Message) -> str:
    """Turn ``stop_reason`` into what YOUR code should do next."""
    actions = {
        "end_turn": "done",
        "stop_sequence": "done",
        "max_tokens": "raise_max_tokens",
        "tool_use": "run_tools",
        "pause_turn": "resume",
        "refusal": "refused",
    }
    try:
        return actions[message.stop_reason]  # type: ignore[index]
    except KeyError:
        raise ValueError(f"unknown stop_reason: {message.stop_reason!r}") from None


# --------------------------------------------------------------------------- exercise 3 ----
def ask(
    client: Any,
    question: str,
    *,
    system: str | None = None,
    model: str = MODEL,
    max_tokens: int = 1024,
) -> str:
    """One question in, one string out."""
    kwargs: dict[str, Any] = {}
    if system is not None:  # never send system=None: only include it when there is one
        kwargs["system"] = system
    reply = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": question}],
        **kwargs,
    )
    return extract_text(reply)


# --------------------------------------------------------------------------- exercise 4 ----
class Conversation:
    """A chat that remembers -- because WE keep the history and re-send it every turn."""

    def __init__(
        self, client: Any, *, system: str | None = None, model: str = MODEL, max_tokens: int = 1024
    ) -> None:
        self.client = client
        self.system = system
        self.model = model
        self.max_tokens = max_tokens
        self.messages: list[dict[str, Any]] = []

    def say(self, text: str) -> str:
        self.messages.append({"role": "user", "content": text})
        kwargs: dict[str, Any] = {}
        if self.system is not None:
            kwargs["system"] = self.system
        try:
            reply = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                messages=self.messages,
                **kwargs,
            )
        except BaseException:
            # Roll back, or the history ends with an unanswered user message and the NEXT call
            # would send two user turns in a row.
            self.messages.pop()
            raise
        answer = extract_text(reply)
        self.messages.append({"role": "assistant", "content": answer})
        return answer

    def reset(self) -> None:
        self.messages.clear()


# --------------------------------------------------------------------------- exercise 5 ----
@dataclass(frozen=True)
class Prices:
    """Dollars per MILLION tokens."""

    input: float
    output: float
    cache_read_multiplier: float = 0.1  # a round number: real cache reads are 5-10% (see module 12)
    cache_write_multiplier: float = 1.25  # writing to the cache costs ~125% of normal


OPUS_5_5 = Prices(input=4.0, output=20.0)
SONNET_5_5 = Prices(input=2.0, output=10.0)
HAIKU_5_5 = Prices(input=0.10, output=0.50)


def cost_usd(usage: Any, prices: Prices) -> float:
    """Dollar cost of one response, from its ``usage`` object."""
    cache_read = getattr(usage, "cache_read_input_tokens", None) or 0
    cache_write = getattr(usage, "cache_creation_input_tokens", None) or 0
    dollars = (
        usage.input_tokens * prices.input
        + usage.output_tokens * prices.output
        + cache_read * prices.input * prices.cache_read_multiplier
        + cache_write * prices.input * prices.cache_write_multiplier
    )
    return dollars / 1_000_000


# --------------------------------------------------------------------------- exercise 6 ----
def stream_text(
    client: Any,
    question: str,
    on_chunk: Callable[[str], None] | None = None,
    *,
    model: str = MODEL,
    max_tokens: int = 1024,
) -> str:
    """Stream a reply, calling ``on_chunk`` for each piece, and return the full text."""
    pieces: list[str] = []
    with client.messages.stream(
        model=model,
        max_tokens=max_tokens,
        messages=[{"role": "user", "content": question}],
    ) as stream:
        for piece in stream.text_stream:
            pieces.append(piece)
            if on_chunk is not None:
                on_chunk(piece)
    return "".join(pieces)


# --------------------------------------------------------------------------- exercise 7 ----
def classify_error(exc: BaseException) -> str:
    """Name the kind of failure so the caller can decide what to do. Most specific class first!"""
    if isinstance(exc, anthropic.RateLimitError):
        return "rate_limited"
    if isinstance(exc, anthropic.AuthenticationError):
        return "bad_credentials"
    if isinstance(exc, anthropic.PermissionDeniedError):
        return "not_allowed"
    if isinstance(exc, anthropic.NotFoundError):
        return "not_found"
    if isinstance(exc, anthropic.BadRequestError):
        return "bad_request"
    if isinstance(exc, anthropic.InternalServerError):  # also covers OverloadedError (529)
        return "server_busy"
    if isinstance(exc, anthropic.APITimeoutError):  # a subclass of APIConnectionError: check first
        return "timeout"
    if isinstance(exc, anthropic.APIConnectionError):
        return "network"
    if isinstance(exc, anthropic.APIStatusError):
        return f"api_error_{exc.status_code}"
    raise exc  # not an API problem at all -- a bug in our code; don't hide it
