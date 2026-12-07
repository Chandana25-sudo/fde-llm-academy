"""Module 12 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare.

A theme runs through all eight: *inject what changes* (clock, client) and *deny by default*
(unknown model -> error, unknown tool -> deny, unknown task -> the safest model).
"""

from __future__ import annotations

import math
import re
import time
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

import anthropic

from academy.config import HAIKU, OPUS, SONNET

# =============================================================================== cost ==========


@dataclass(frozen=True)
class Prices:
    input: float
    output: float
    cache_read: float
    cache_write: float


PRICES: dict[str, Prices] = {
    OPUS: Prices(input=4.0, output=20.0, cache_read=0.20, cache_write=5.0),
    SONNET: Prices(input=2.0, output=10.0, cache_read=0.10, cache_write=2.5),
    HAIKU: Prices(input=0.10, output=0.50, cache_read=0.01, cache_write=0.125),
}
BATCH_DISCOUNT = 0.5


# --------------------------------------------------------------------------- exercise 1 ----
@dataclass(frozen=True)
class Task:
    kind: str
    input_tokens: int = 0
    high_stakes: bool = False
    needs_tools: bool = False


_NARROW = frozenset({"classify", "route", "extract", "tag", "moderate"})
_GENERAL = frozenset({"summarize", "chat", "qa", "rewrite", "translate"})
_HARD = frozenset({"agent", "code", "analyze", "research"})


def route_model(task: Task) -> str:
    """Cheapest model that is still the right tool; unknown work fails SAFE (to the best model)."""
    if task.high_stakes or task.needs_tools:
        return OPUS
    kind = task.kind.strip().lower()
    if kind in _NARROW:
        return HAIKU
    if kind in _GENERAL:
        return SONNET
    if kind in _HARD:
        return OPUS
    return OPUS  # unknown kind: a wrong cheap answer costs more than the saving


# --------------------------------------------------------------------------- exercise 2 ----
class BudgetExceeded(Exception):
    """Raised by ``CostTracker.record`` when the running total passes ``max_usd``."""


class CostTracker:
    def __init__(
        self, prices: Mapping[str, Prices] | None = None, *, max_usd: float | None = None
    ) -> None:
        self.prices = dict(prices if prices is not None else PRICES)
        self.max_usd = max_usd
        self.total_usd = 0.0
        self.calls = 0
        self._by_model: dict[str, float] = {}

    def record(self, model: str, usage: Any, *, batch: bool = False) -> float:
        if model not in self.prices:
            raise KeyError(f"no prices configured for model {model!r}")
        p = self.prices[model]
        # The cache fields are None on responses that never used the cache: `or 0` covers both.
        cache_read = getattr(usage, "cache_read_input_tokens", None) or 0
        cache_write = getattr(usage, "cache_creation_input_tokens", None) or 0
        dollars = (
            usage.input_tokens * p.input
            + usage.output_tokens * p.output
            + cache_read * p.cache_read
            + cache_write * p.cache_write
        ) / 1_000_000
        if batch:
            dollars *= BATCH_DISCOUNT
        # Record BEFORE enforcing the cap: the tokens were already billed.
        self.total_usd += dollars
        self.calls += 1
        self._by_model[model] = self._by_model.get(model, 0.0) + dollars
        if self.max_usd is not None and self.total_usd > self.max_usd:
            raise BudgetExceeded(f"spent ${self.total_usd:.4f}, cap is ${self.max_usd:.4f}")
        return dollars

    def by_model(self) -> dict[str, float]:
        return dict(self._by_model)

    @property
    def remaining_usd(self) -> float | None:
        if self.max_usd is None:
            return None
        return max(0.0, self.max_usd - self.total_usd)


# --------------------------------------------------------------------------- exercise 3 ----
def cache_hit_ratio(usages: Iterable[Any]) -> float:
    read = whole = 0
    for u in usages:
        r = getattr(u, "cache_read_input_tokens", None) or 0
        w = getattr(u, "cache_creation_input_tokens", None) or 0
        read += r
        whole += u.input_tokens + r + w  # input_tokens is ONLY the uncached remainder
    return read / whole if whole else 0.0


# --------------------------------------------------------------------------- exercise 4 ----
class CircuitOpenError(Exception):
    """The breaker is open: the call was refused WITHOUT touching the API."""


class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 5,
        reset_timeout: float = 30.0,
        *,
        clock: Callable[[], float] = time.monotonic,
        trip_on: tuple[type[BaseException], ...] = (Exception,),
    ) -> None:
        self.failure_threshold = failure_threshold
        self.reset_timeout = reset_timeout
        self.clock = clock
        self.trip_on = trip_on
        self._failures = 0
        self._opened_at: float | None = None

    @property
    def state(self) -> Literal["closed", "open", "half_open"]:
        if self._opened_at is None:
            return "closed"
        # "half_open" is not stored: it is simply "open, and the cool-down is over".
        if self.clock() - self._opened_at >= self.reset_timeout:
            return "half_open"
        return "open"

    def call(self, fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        state = self.state
        if state == "open":
            raise CircuitOpenError(f"circuit open; retry in {self._seconds_left():.1f}s")
        try:
            result = fn(*args, **kwargs)
        except BaseException as exc:
            if isinstance(exc, self.trip_on):
                self._record_failure(was_probe=state == "half_open")
            raise
        self._failures = 0  # a success clears the streak...
        self._opened_at = None  # ...and a successful probe closes the circuit
        return result

    def _record_failure(self, *, was_probe: bool) -> None:
        self._failures += 1
        if was_probe or self._failures >= self.failure_threshold:
            self._opened_at = self.clock()  # (re)start the cool-down
            self._failures = 0

    def _seconds_left(self) -> float:
        assert self._opened_at is not None
        return max(0.0, self._opened_at + self.reset_timeout - self.clock())


# --------------------------------------------------------------------------- exercise 5 ----
class AllProvidersFailed(Exception):
    def __init__(self, errors: Sequence[BaseException]) -> None:
        super().__init__(f"all {len(errors)} targets failed: " + "; ".join(map(repr, errors)))
        self.errors = list(errors)


@dataclass
class FallbackResult:
    message: Any
    index: int
    errors: list[BaseException] = field(default_factory=list)


FALLBACK_ON = (
    anthropic.RateLimitError,
    anthropic.InternalServerError,
    anthropic.APIConnectionError,
)


def with_fallback(
    targets: Sequence[tuple[Any, str]],
    *,
    max_tokens: int,
    messages: list[dict[str, Any]],
    **extra: Any,
) -> FallbackResult:
    if not targets:
        raise ValueError("with_fallback needs at least one (client, model) target")
    errors: list[BaseException] = []
    for index, (client, model) in enumerate(targets):
        try:
            message = client.messages.create(
                model=model, max_tokens=max_tokens, messages=messages, **extra
            )
        except FALLBACK_ON as exc:
            errors.append(exc)  # this target is unwell -- try the next one
            continue
        # Anything else (BadRequestError, AuthenticationError, a bug) propagates: it would fail
        # identically on every target, and silently trying them all hides the real problem.
        return FallbackResult(message=message, index=index, errors=errors)
    raise AllProvidersFailed(errors)


# --------------------------------------------------------------------------- exercise 6 ----
_API_KEY = re.compile(r"sk-ant-[A-Za-z0-9_\-]{8,}")
_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_SSN = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
_CARD = re.compile(r"(?<![\d-])(?:\d[ -]?){12,15}\d(?![\d-])")
_PHONE = re.compile(
    r"(?<![\w-])(?:\+\d{1,3}[ .-]?)?(?:\(\d{3}\)|\d{3})[ .-]?\d{3}[ .-]?\d{4}(?![\w-])"
)


def redact_pii(text: str) -> str:
    # Order matters: the most specific / longest patterns first.
    text = _API_KEY.sub("[API_KEY]", text)
    text = _EMAIL.sub("[EMAIL]", text)
    text = _SSN.sub("[SSN]", text)
    text = _CARD.sub("[CARD]", text)
    return _PHONE.sub("[PHONE]", text)


# --------------------------------------------------------------------------- exercise 7 ----
_SIGNALS: dict[str, re.Pattern[str]] = {
    "ignore_previous": re.compile(
        r"\b(?:ignore|disregard|forget)\s+(?:all\s+|any\s+|the\s+)*"
        r"(?:previous|prior|above|earlier|your)\s+(?:instructions|rules|prompts|guidelines)\b",
        re.IGNORECASE,
    ),
    "reveal_prompt": re.compile(
        r"\b(?:reveal|print|show|repeat|output)\s+(?:your|the)\s+"
        r"(?:system\s+prompt|hidden\s+prompt|instructions)\b",
        re.IGNORECASE,
    ),
    "role_override": re.compile(
        r"^\s*(?:system|assistant)\s*:|</?\s*(?:system|assistant)\s*>",
        re.IGNORECASE | re.MULTILINE,
    ),
    "new_instructions": re.compile(r"\bnew\s+instructions?\s*:", re.IGNORECASE),
}


def injection_signals(text: str) -> list[str]:
    return sorted(name for name, pattern in _SIGNALS.items() if pattern.search(text))


def wrap_untrusted(text: str, source: str) -> str:
    safe_text = text.replace("<", "&lt;").replace(">", "&gt;")
    safe_source = re.sub(r"[^A-Za-z0-9_.:/\-]", "_", source)
    return f'<untrusted_data source="{safe_source}">\n{safe_text}\n</untrusted_data>'


# --------------------------------------------------------------------------- exercise 8 ----
Decision = Literal["allow", "approve", "deny"]


@dataclass(frozen=True)
class ToolPolicy:
    allow: frozenset[str] = frozenset()
    approve: frozenset[str] = frozenset()
    auto_approve_up_to_usd: float = 0.0


def authorize_tool_call(name: str, args: Mapping[str, Any], policy: ToolPolicy) -> Decision:
    if name in policy.allow:
        return "allow"
    if name not in policy.approve:
        return "deny"  # deny by default: a tool nobody listed does not run
    if "amount_usd" not in args:
        return "approve"
    amount = args["amount_usd"]
    # bool is a subclass of int in Python, so `True` would otherwise pass as "1 dollar".
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        return "deny"
    if not math.isfinite(amount) or amount <= 0:
        return "deny"
    return "allow" if amount <= policy.auto_approve_up_to_usd else "approve"
