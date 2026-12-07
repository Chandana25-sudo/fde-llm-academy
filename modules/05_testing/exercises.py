"""Module 05 -- YOUR exercises. Implement each function, then run:

    uv run academy test 5        # stops at the first failure, with a readable message

This module is different from the others: the point is not clever algorithms, it is writing code
that is EASY TO TEST. Every exercise gives the code a *seam* -- a place where a test can plug in a
fake -- instead of reaching for the real world:

    the environment  -> pass it in            (exercise 1)
    the clock        -> pass it in            (exercises 2, 6)
    the HTTP client  -> pass it in            (exercises 3, 5, 6)
    the Claude client-> pass it in            (exercises 4, 6)
    the filesystem   -> pass a path in        (exercise 8)

Exercise 7 flips the game: you write the *test cases* and the grader plants bugs to see whether
your cases catch them.

Work top to bottom. Stuck? Read the hint under the function, re-read the matching README section,
and only then peek at solutions.py.
"""

from __future__ import annotations

import difflib  # noqa: F401  (you may want it in exercise 8)
import os  # noqa: F401  (you need it in exercise 1)
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from anthropic.types import Message

from academy.config import HAIKU


# =============================================================================== given ====
# Small pieces you do NOT have to write.
class FakeClock:
    """A clock you control. ``clock()`` returns "now"; time only moves when YOU move it.

    Tests pass this to anything that would otherwise call ``time.monotonic()``/``time.sleep()``,
    so a 10-minute expiry is tested in microseconds. (Same idea as ``vi.useFakeTimers()``.)
    """

    def __init__(self, start: float = 1000.0) -> None:
        self.now = start
        self.sleeps: list[float] = []  # every sleep() the code under test asked for

    def __call__(self) -> float:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += seconds

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


class HelpdeskError(Exception):
    """The helpdesk API failed (or could not be reached)."""


class TicketNotFound(HelpdeskError):
    def __init__(self, ticket_id: int) -> None:
        super().__init__(f"ticket {ticket_id} not found")
        self.ticket_id = ticket_id


def extract_text(message: Message) -> str:
    """Join every ``text`` block of a reply (ignores thinking / tool_use blocks)."""
    return "".join(block.text for block in message.content if block.type == "text")


# --------------------------------------------------------------------------- exercise 1 ----
@dataclass(frozen=True)
class Settings:
    """(Given.) What the app needs from its environment."""

    helpdesk_url: str
    model: str
    max_retries: int
    dry_run: bool


DEFAULT_HELPDESK_URL = "https://helpdesk.example.test"


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    """Build ``Settings`` from environment variables -- in a way a test can control.

        HELPDESK_URL        default DEFAULT_HELPDESK_URL; a trailing "/" is removed
        TRIAGE_MODEL        default HAIKU
        TRIAGE_MAX_RETRIES  an int, default 2. Anything else -> ValueError whose message names
                            the variable (so the customer's ops team can fix the right one)
        TRIAGE_DRY_RUN      "1", "true", "yes", "on" (any case) -> True; anything else -> False

    ``env`` is the seam: when it is given, read ONLY from it; when it is ``None``, read
    ``os.environ`` -- at CALL time, not at import time (a monkeypatched variable must be seen).

    Trap: ``env or os.environ`` is wrong. An empty dict is falsy, so a test that passes ``{}``
    ("no variables at all") would silently read the real environment. Compare with ``is None``.
    """
    raise NotImplementedError("exercise 1: load_settings")


# --------------------------------------------------------------------------- exercise 2 ----
class TTLCache:
    """A cache whose entries expire ``ttl_seconds`` after they were set.

    Think "don't pay Claude twice for the same ticket within 10 minutes". ``__init__`` is given;
    note the seam: ``clock`` defaults to ``time.monotonic`` but a test passes a ``FakeClock``.

    Rules (``age = clock() - stored_at``):
      * ``set(key, value)`` stores the value and the time. Setting again REFRESHES the timer.
      * ``get(key, default=None)`` returns the value while ``age < ttl_seconds``. At exactly
        ``ttl_seconds`` it is expired: return ``default`` and drop the entry.
      * ``len(cache)`` counts only entries that have NOT expired.
    """

    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.ttl_seconds = ttl_seconds
        self.clock = clock
        self._data: dict[str, tuple[float, Any]] = {}  # key -> (stored_at, value)

    def set(self, key: str, value: Any) -> None:
        raise NotImplementedError("exercise 2: TTLCache.set")

    def get(self, key: str, default: Any = None) -> Any:
        raise NotImplementedError("exercise 2: TTLCache.get")

    def __len__(self) -> int:
        raise NotImplementedError("exercise 2: TTLCache.__len__")


# --------------------------------------------------------------------------- exercise 3 ----
def fetch_ticket(http: httpx.Client, ticket_id: int) -> dict[str, Any]:
    """GET ``/tickets/{ticket_id}`` with the client you were given; return the parsed JSON.

    The caller owns the client (base URL, timeouts, auth), so a test can hand in one wired to
    ``httpx.MockTransport``. Never build an ``httpx.Client`` in here.

      * send the header ``Accept: application/json``
      * 404                     -> raise ``TicketNotFound(ticket_id)``
      * any other status >= 400 -> raise ``HelpdeskError`` whose message contains the status code
      * network trouble (``httpx.TransportError``: connect errors, timeouts, ...)
                                -> raise ``HelpdeskError`` (chain it with ``from exc``)
    """
    raise NotImplementedError("exercise 3: fetch_ticket")


# --------------------------------------------------------------------------- exercise 4 ----
SUMMARY_SYSTEM = "Summarize the support ticket in one sentence. Output only the summary."
MAX_BODY_CHARS = 4000  # cost guard: never send an unbounded customer paste to the model
EMPTY_TICKET = "(empty ticket)"


def summarize_ticket(
    claude: Any,
    ticket: Mapping[str, Any],
    *,
    model: str = HAIKU,
    max_tokens: int = 300,
) -> str:
    """Ask Claude for a one-sentence summary of ``ticket`` (a dict with ``subject`` and ``body``).

      * body empty or only whitespace -> return ``EMPTY_TICKET`` WITHOUT calling the API
        (an LLM call you can skip is the cheapest one)
      * otherwise send ONE user message ``f"Subject: {subject}\\n\\n{body}"`` with
        ``system=SUMMARY_SYSTEM``; the body is cut to its first ``MAX_BODY_CHARS`` characters
      * return the reply text, stripped (use the given ``extract_text``)

    ``claude`` is the seam: the first argument, never created in here.
    """
    raise NotImplementedError("exercise 4: summarize_ticket")


# --------------------------------------------------------------------------- exercise 5 ----
Route = httpx.Response | dict | Callable[[httpx.Request], httpx.Response]


def make_mock_client(
    routes: Mapping[str, Route],
    *,
    base_url: str = DEFAULT_HELPDESK_URL,
) -> tuple[httpx.Client, list[httpx.Request]]:
    """Build a reusable HTTP test double: an ``httpx.Client`` that never touches the network.

    ``routes`` maps ``"METHOD /path"`` (e.g. ``"GET /tickets/7"``) to what to answer:
      * an ``httpx.Response``                  -> returned as is
      * a ``dict``                             -> a 200 response with that JSON body
      * a function ``(request) -> Response``   -> called, so a test can inspect the request

    Return ``(client, seen)``. ``client`` uses ``base_url`` and ``httpx.MockTransport``; ``seen``
    is a list that receives EVERY request, in order (tests assert on it afterwards).

    A request that matches no route is a bug in the test or the code: raise ``AssertionError``
    whose message starts with ``"unexpected request: GET /path"`` and lists the known routes.
    A fake that quietly answers 200 to everything hides bugs.

    Hint: ``request.method`` and ``request.url.path`` build the key.
    """
    raise NotImplementedError("exercise 5: make_mock_client")


# --------------------------------------------------------------------------- exercise 6 ----
def triage_ticket(
    http: httpx.Client, claude: Any, ticket_id: int, cache: TTLCache
) -> dict[str, Any]:
    """Fetch a ticket, summarize it, and cache the summary -- three seams in one function.

    Returns ``{"ticket_id": ..., "summary": ..., "cached": bool}``.

      * key = ``f"summary:{ticket_id}"``. A cache hit returns immediately with ``cached=True``:
        NO HTTP request and NO Claude call.
      * a miss -> ``fetch_ticket`` -> ``summarize_ticket`` -> ``cache.set`` -> ``cached=False``
      * if the ticket does not exist, ``TicketNotFound`` propagates; Claude is never called and
        nothing is cached.

    Edge case that bites: an empty summary ("") is a legitimate cached value. Test for a hit with
    ``is not None``, not with truthiness.
    """
    raise NotImplementedError("exercise 6: triage_ticket")


# --------------------------------------------------------------------------- exercise 7 ----
def format_price(cents: int) -> str:
    """(Given -- the code under test.) 1999 -> '$19.99', -250 -> '-$2.50', 123456789 -> '$1,234,567.89'."""
    sign = "-" if cents < 0 else ""
    dollars, remainder = divmod(abs(cents), 100)
    return f"{sign}${dollars:,}.{remainder:02d}"


def price_cases() -> list[tuple[int, str]]:
    """Write the test table: a list of ``(cents, expected_string)`` for ``format_price``.

    The grader checks your table two ways: every case must PASS against the real
    ``format_price`` above, and the table must FAIL on each of five buggy copies of it. Bugs that
    real code ships (think boundaries, not volume -- six sharp cases beat sixty similar ones):

      * forgets the thousands separator
      * forgets to zero-pad the cents
      * mishandles negative amounts
      * mishandles zero
      * gets the separator wrong exactly AT a boundary

    You are writing what ``@pytest.mark.parametrize("cents, expected", price_cases())`` would run.
    """
    raise NotImplementedError("exercise 7: price_cases")


# --------------------------------------------------------------------------- exercise 8 ----
def check_golden(actual: str, path: Path, *, update: bool = False) -> None:
    """Compare ``actual`` with the "golden" file at ``path`` (a snapshot test, by hand).

    * ``update=True``  -> write ``actual`` to ``path`` (create parent folders) and return.
    * file missing     -> raise ``AssertionError`` that names the path and says to create it
                          with ``update=True``. A golden that is created silently on the first
                          run makes the test pass forever, however wrong the output.
    * contents equal   -> return. Treat ``\\r\\n`` and ``\\n`` as the same.
    * contents differ  -> raise ``AssertionError`` containing a unified diff
                          (``difflib.unified_diff`` of golden vs actual) so the failure shows
                          exactly which lines changed.
    """
    raise NotImplementedError("exercise 8: check_golden")
