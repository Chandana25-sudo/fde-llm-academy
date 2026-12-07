"""Module 05 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare.

The pattern in every one of them: the real world (environment, clock, HTTP, Claude, disk) comes IN
as an argument. That single habit is what makes the tests instant, free and deterministic.
"""

from __future__ import annotations

import difflib
import os
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
from anthropic.types import Message

from academy.config import HAIKU


# =============================================================================== given ====
class FakeClock:
    """A clock you control. ``clock()`` returns "now"; time only moves when YOU move it."""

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
    helpdesk_url: str
    model: str
    max_retries: int
    dry_run: bool


DEFAULT_HELPDESK_URL = "https://helpdesk.example.test"
_TRUTHY = {"1", "true", "yes", "on"}


def load_settings(env: Mapping[str, str] | None = None) -> Settings:
    # `is None`, NOT `env or os.environ`: an empty dict means "no variables", not "use the real ones".
    source = os.environ if env is None else env  # looked up per call, so monkeypatch is visible

    raw_retries = source.get("TRIAGE_MAX_RETRIES", "2")
    try:
        max_retries = int(raw_retries)
    except ValueError:
        raise ValueError(f"TRIAGE_MAX_RETRIES must be an integer, got {raw_retries!r}") from None

    return Settings(
        helpdesk_url=source.get("HELPDESK_URL", DEFAULT_HELPDESK_URL).rstrip("/"),
        model=source.get("TRIAGE_MODEL", HAIKU),
        max_retries=max_retries,
        dry_run=source.get("TRIAGE_DRY_RUN", "").strip().lower() in _TRUTHY,
    )


# --------------------------------------------------------------------------- exercise 2 ----
class TTLCache:
    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        self.ttl_seconds = ttl_seconds
        self.clock = clock
        self._data: dict[str, tuple[float, Any]] = {}  # key -> (stored_at, value)

    def _alive(self, stored_at: float) -> bool:
        # Strictly "<": at exactly ttl_seconds the entry is already expired.
        return self.clock() - stored_at < self.ttl_seconds

    def set(self, key: str, value: Any) -> None:
        self._data[key] = (self.clock(), value)  # overwriting refreshes the timer

    def get(self, key: str, default: Any = None) -> Any:
        entry = self._data.get(key)
        if entry is None:
            return default
        stored_at, value = entry
        if not self._alive(stored_at):
            del self._data[key]
            return default
        return value

    def __len__(self) -> int:
        self._data = {k: (t, v) for k, (t, v) in self._data.items() if self._alive(t)}
        return len(self._data)


# --------------------------------------------------------------------------- exercise 3 ----
def fetch_ticket(http: httpx.Client, ticket_id: int) -> dict[str, Any]:
    try:
        response = http.get(f"/tickets/{ticket_id}", headers={"Accept": "application/json"})
    except httpx.TransportError as exc:  # connect errors AND timeouts
        raise HelpdeskError(f"could not reach the helpdesk: {exc}") from exc
    if response.status_code == 404:
        raise TicketNotFound(ticket_id)
    if response.status_code >= 400:
        raise HelpdeskError(f"helpdesk returned HTTP {response.status_code}")
    return response.json()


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
    body = str(ticket.get("body", ""))
    if not body.strip():
        return EMPTY_TICKET  # the cheapest LLM call is the one you do not make
    reply = claude.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=SUMMARY_SYSTEM,
        messages=[
            {
                "role": "user",
                "content": f"Subject: {ticket.get('subject', '')}\n\n{body[:MAX_BODY_CHARS]}",
            }
        ],
    )
    return extract_text(reply).strip()


# --------------------------------------------------------------------------- exercise 5 ----
Route = httpx.Response | dict | Callable[[httpx.Request], httpx.Response]


def make_mock_client(
    routes: Mapping[str, Route],
    *,
    base_url: str = DEFAULT_HELPDESK_URL,
) -> tuple[httpx.Client, list[httpx.Request]]:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)  # record first: even a rejected request is worth seeing
        key = f"{request.method} {request.url.path}"
        route = routes.get(key)
        if route is None:
            raise AssertionError(f"unexpected request: {key} (known routes: {sorted(routes)})")
        if isinstance(route, httpx.Response):
            return route
        if isinstance(route, dict):
            return httpx.Response(200, json=route)
        return route(request)

    client = httpx.Client(base_url=base_url, transport=httpx.MockTransport(handler))
    return client, seen


# --------------------------------------------------------------------------- exercise 6 ----
def triage_ticket(
    http: httpx.Client, claude: Any, ticket_id: int, cache: TTLCache
) -> dict[str, Any]:
    key = f"summary:{ticket_id}"
    hit = cache.get(key)
    if hit is not None:  # NOT `if hit:` -- an empty summary is still a cache hit
        return {"ticket_id": ticket_id, "summary": hit, "cached": True}
    ticket = fetch_ticket(http, ticket_id)  # raises TicketNotFound before Claude is involved
    summary = summarize_ticket(claude, ticket)
    cache.set(key, summary)
    return {"ticket_id": ticket_id, "summary": summary, "cached": False}


# --------------------------------------------------------------------------- exercise 7 ----
def format_price(cents: int) -> str:
    """(Given -- the code under test.) 1999 -> '$19.99', -250 -> '-$2.50', 123456789 -> '$1,234,567.89'."""
    sign = "-" if cents < 0 else ""
    dollars, remainder = divmod(abs(cents), 100)
    return f"{sign}${dollars:,}.{remainder:02d}"


def price_cases() -> list[tuple[int, str]]:
    # One case per bug class, each placed where that bug actually shows itself.
    return [
        (0, "$0.00"),  # zero is its own special case
        (5, "$0.05"),  # cents below 10 need zero-padding
        (1999, "$19.99"),  # the boring happy path
        (100000, "$1,000.00"),  # EXACTLY the first value that needs a separator: boundary
        (123456789, "$1,234,567.89"),  # more than one separator
        (-250, "-$2.50"),  # sign goes before the dollar sign
    ]


# --------------------------------------------------------------------------- exercise 8 ----
def check_golden(actual: str, path: Path, *, update: bool = False) -> None:
    if update:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(actual, encoding="utf-8")
        return
    if not path.exists():
        raise AssertionError(
            f"golden file {path} does not exist. If the output is correct, create it with "
            "update=True, REVIEW it, and commit it."
        )
    expected = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    if expected == actual.replace("\r\n", "\n"):
        return
    diff = "\n".join(
        difflib.unified_diff(
            expected.splitlines(), actual.splitlines(), "golden", "actual", lineterm=""
        )
    )
    raise AssertionError(
        f"output no longer matches {path}:\n{diff}\n"
        "(if the change is intended, re-run with update=True and review the diff)"
    )
