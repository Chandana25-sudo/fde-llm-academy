"""Module 07 -- YOUR exercises. Implement each function, then run:

    uv run academy test 7        # stops at the first failure, with a readable message

Work top to bottom: later exercises reuse earlier ones. Stuck? Read the hint under the function,
re-read the matching section of README.md, and only then peek at solutions.py.

Habit to build: every function takes ``client`` as its FIRST argument and never creates one. That
is what lets the tests (and your offline lessons) swap in a fake.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import anthropic  # noqa: F401  (you need it in exercise 7)
from anthropic.types import Message

from academy.config import MODEL


# --------------------------------------------------------------------------- exercise 1 ----
def extract_text(message: Message) -> str:
    """Join the text of every ``text`` block in ``message.content``.

    ``content`` is a LIST of blocks. A block's ``.type`` says what it is: "text", "thinking",
    "tool_use", ... Only text blocks have ``.text``. Ignore everything else.

    Hint: ``"".join(...)`` over a generator that filters on ``block.type``.
    """
    raise NotImplementedError("exercise 1: extract_text")


# --------------------------------------------------------------------------- exercise 2 ----
def next_action(message: Message) -> str:
    """Map ``message.stop_reason`` to what your code should do next.

        end_turn, stop_sequence -> "done"
        max_tokens              -> "raise_max_tokens"   (the answer was cut off!)
        tool_use                -> "run_tools"
        pause_turn              -> "resume"
        refusal                 -> "refused"

    Any other value: raise ``ValueError`` -- a surprise should be loud, not silently ignored.
    """
    raise NotImplementedError("exercise 2: next_action")


# --------------------------------------------------------------------------- exercise 3 ----
def ask(
    client: Any,
    question: str,
    *,
    system: str | None = None,
    model: str = MODEL,
    max_tokens: int = 1024,
) -> str:
    """Send ONE user message and return the reply text (use ``extract_text``).

    Pass ``system=...`` to the API only when a system prompt was given. Sending ``system=None`` is
    a classic first-day bug: build a ``kwargs`` dict and only add the key when you have a value.
    """
    raise NotImplementedError("exercise 3: ask")


# --------------------------------------------------------------------------- exercise 4 ----
class Conversation:
    """A chat that remembers. The API does NOT remember -- this class does, by re-sending history.

    ``self.messages`` is the list you send on every call. ``say()`` must:
      1. append the user's text as {"role": "user", "content": text}
      2. call ``client.messages.create(...)`` with the WHOLE list
      3. append the reply as {"role": "assistant", "content": <reply text>}
      4. return the reply text

    Edge case that bites in production: if the API call RAISES, remove the user message you just
    appended before re-raising. Otherwise the next call sends two user turns in a row.
    """

    def __init__(
        self, client: Any, *, system: str | None = None, model: str = MODEL, max_tokens: int = 1024
    ) -> None:
        self.client = client
        self.system = system
        self.model = model
        self.max_tokens = max_tokens
        self.messages: list[dict[str, Any]] = []

    def say(self, text: str) -> str:
        raise NotImplementedError("exercise 4: Conversation.say")

    def reset(self) -> None:
        self.messages.clear()


# --------------------------------------------------------------------------- exercise 5 ----
@dataclass(frozen=True)
class Prices:
    """Dollars per MILLION tokens. (Given -- no work needed.)"""

    input: float
    output: float
    cache_read_multiplier: float = 0.1  # a round number: real cache reads are 5-10% (see module 12)
    cache_write_multiplier: float = 1.25  # writing to the cache costs ~125% of normal


OPUS_5_5 = Prices(input=4.0, output=20.0)
SONNET_5_5 = Prices(input=2.0, output=10.0)
HAIKU_5_5 = Prices(input=0.10, output=0.50)


def cost_usd(usage: Any, prices: Prices) -> float:
    """Dollar cost of one response, computed from ``response.usage``.

        input_tokens                 * prices.input
      + output_tokens                * prices.output
      + cache_read_input_tokens      * prices.input * prices.cache_read_multiplier
      + cache_creation_input_tokens  * prices.input * prices.cache_write_multiplier
      -------------------------------------------------------------------------- / 1,000,000

    The two cache fields can be ``None`` (not every response has them): treat None as 0.
    """
    raise NotImplementedError("exercise 5: cost_usd")


# --------------------------------------------------------------------------- exercise 6 ----
def stream_text(
    client: Any,
    question: str,
    on_chunk: Callable[[str], None] | None = None,
    *,
    model: str = MODEL,
    max_tokens: int = 1024,
) -> str:
    """Stream the reply. Call ``on_chunk(piece)`` for every piece (if given); return the full text.

    Shape of the real SDK call (a context manager, like ``with open(...)``):

        with client.messages.stream(model=..., max_tokens=..., messages=[...]) as stream:
            for piece in stream.text_stream:
                ...
    """
    raise NotImplementedError("exercise 6: stream_text")


# --------------------------------------------------------------------------- exercise 7 ----
def classify_error(exc: BaseException) -> str:
    """Name the kind of failure, using the SDK's typed exceptions.

        RateLimitError        -> "rate_limited"
        AuthenticationError   -> "bad_credentials"
        PermissionDeniedError -> "not_allowed"
        NotFoundError         -> "not_found"
        BadRequestError       -> "bad_request"
        InternalServerError   -> "server_busy"     (529 OverloadedError is a subclass of this)
        APITimeoutError       -> "timeout"
        APIConnectionError    -> "network"
        any other APIStatusError -> f"api_error_{exc.status_code}"
        anything that is not an anthropic error -> re-raise it (it is a bug, not an API problem)

    Order matters: a subclass must be tested BEFORE its parent class. Look at which error is the
    parent of which in README.md section 7 (APITimeoutError is a kind of APIConnectionError!).
    """
    raise NotImplementedError("exercise 7: classify_error")
