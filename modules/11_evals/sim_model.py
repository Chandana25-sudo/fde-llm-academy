"""A SIMULATED support-ticket classifier, so the eval lessons run offline and deterministically.

This is not a language model. It is a keyword machine whose behaviour changes when the *system
prompt* changes, which is enough to practise the loop that matters in module 11:

    change the prompt -> run the eval -> compare -> keep or revert

Three prompt versions are defined. Each adds rules, and -- like a real prompt edit -- the rules fix
some tickets and break others. In live mode the same lesson code would call a real model instead;
only ``simulated_model`` is swapped out.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from anthropic.types import Message

from academy.config import MODEL
from academy.fakes import FakeAnthropic, text_message
from academy.llm import text_of

PROMPT_V1 = (
    "Classify the support ticket into exactly one label: billing, bug, how_to, account, other. "
    "Reply with the label only."
)
PROMPT_V2 = PROMPT_V1 + (
    "\nRules:"
    "\n- If something in the product is broken or failing, the label is bug, even if the ticket "
    "mentions login or payments."
    "\n- Price or plan changes are billing."
    "\n- Questions about workspace ownership are account."
)
PROMPT_V3 = PROMPT_V2 + (
    "\n- If the customer was charged incorrectly, the label is billing even if something also broke."
    "\n- Tickets can be written in any language; classify them the same way."
    "\n- Requests to change profile details such as an email address are account."
    "\n- Asking where to find something, or how to export data, is how_to."
)

PROMPTS = {"v1": PROMPT_V1, "v2": PROMPT_V2, "v3": PROMPT_V3}

# What the "model" understands with no extra rules (keyword lists, lowercase substrings).
BILLING = ["charged", "invoice", "refund", "subscription"]
ACCOUNT = ["password", "locked", "login", "my account"]
BUG = ["crash", "error", "does nothing", "freez"]
HOW_TO = ["how do i", "how to", "can i", "where do i"]
MONEY = ["charged", "refund"]  # only consulted when the "charged incorrectly" rule is present


def classify(text: str, system: str) -> str:
    """Which label does this ticket get under this system prompt?"""
    t = text.lower()
    billing, account, bug, how_to = list(BILLING), list(ACCOUNT), list(BUG), list(HOW_TO)

    if "even if the ticket mentions" in system:  # v2: broken things are bugs
        bug += ["failed", "yesterday", "spins"]
    if "Price or plan" in system:
        billing += ["price", "plan"]
    if "workspace ownership" in system:
        account += ["ownership"]
    if "any language" in system:  # v3
        billing += ["cobraron", "reembolso"]
        account += ["contraseña", "iniciar sesión"]
    if "profile details" in system:
        account += ["email address"]
    if "where to find" in system:
        how_to += ["what's the way", "is there", "find"]

    groups = {"billing": billing, "account": account, "bug": bug, "how_to": how_to}
    order = ["billing", "account", "bug", "how_to"]  # v1: the first group that matches wins
    if "even if the ticket mentions" in system:
        order = ["bug", "billing", "account", "how_to"]
    if "charged incorrectly" in system and any(w in t for w in MONEY):
        order = ["billing", "bug", "account", "how_to"]
    for label in order:
        if any(w in t for w in groups[label]):
            return label
    return "other"


def simulated_model(kwargs: dict[str, Any]) -> Message:
    """A ``FakeAnthropic`` script entry: reads the request, answers with a label and real-shaped usage."""
    system = kwargs.get("system", "")
    ticket = kwargs["messages"][0]["content"]
    return text_message(
        classify(ticket, system),
        input_tokens=(len(system) + len(ticket)) // 4,  # ~4 characters per token
        output_tokens=3,
    )


class SimClock:
    """A fake stopwatch: ``clock()`` returns ``now``; the simulated system advances it."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def simulated_client(n_calls: int = 1000) -> FakeAnthropic:
    """A FakeAnthropic that answers up to ``n_calls`` requests with ``simulated_model``."""
    return FakeAnthropic([simulated_model] * n_calls)


def make_system(
    client: Any, prompt: str, *, meter: Any = None, clock: SimClock | None = None
) -> Callable[[str], str]:
    """Build ``system_fn(ticket) -> label`` around any client with ``messages.create``.

    ``meter`` (a UsageMeter) records tokens. ``clock`` (offline only) makes each call "take"
    0.30 s plus 2 ms per input token, so a longer prompt is visibly slower -- as it is for real.
    """

    def system(ticket: str) -> str:
        reply = client.messages.create(
            model=MODEL,
            max_tokens=16,
            system=prompt,
            messages=[{"role": "user", "content": ticket}],
        )
        if meter is not None:
            meter.add(reply)
        if clock is not None:
            clock.now += 0.30 + 0.002 * reply.usage.input_tokens
        return text_of(reply).strip()

    return system
