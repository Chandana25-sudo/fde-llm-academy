"""Module 09 -- YOUR exercises. Implement each function, then run:

    uv run academy test 9        # stops at the first failure, with a readable message

Work top to bottom: later exercises reuse earlier ones (``execute_tool_calls`` uses
``validate_args`` and ``ApprovalGate``; ``run_agent`` uses ``tool_schema_from_model`` and
``execute_tool_calls``). Stuck? Read the hint under the function, re-read the matching section of
README.md, and only then peek at solutions.py.

The tests script whole agent conversations with ``FakeAnthropic`` and ``tool_use_message`` (see
src/academy/fakes.py), so a multi-step agent is as deterministic as any other unit test.
"""

from __future__ import annotations

import functools  # noqa: F401  (exercise 7)
import json  # noqa: F401  (exercises 5 and 7)
import re  # noqa: F401  (exercise 2)
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ValidationError  # noqa: F401  (exercises 3 and 7)

from academy.config import MODEL


# ----------------------------------------------------------------------- given: shared pieces ----
# Everything in this block is complete -- no work needed. Read it: the exercises use it.
@dataclass(frozen=True)
class Tool:
    """One tool the agent may use. Claude sees ``name``, ``description`` and the schema of
    ``args_model``; YOUR code runs ``func``."""

    name: str
    description: str
    args_model: type[BaseModel]  # the shape of the arguments (also the validator)
    func: Callable[[Any], Any]  # called with the VALIDATED args_model instance
    writes: bool = False  # True -> has side effects -> must pass the approval gate


class ToolArgError(ValueError):
    """Claude's arguments did not fit the tool's schema. The message is written FOR Claude."""


@dataclass
class AgentResult:
    """What ``run_agent`` returns: the answer AND the evidence."""

    answer: str | None  # the final text; None when we stopped early
    stop: str  # "done" | "max_steps" | "refused" | "truncated"
    steps: int  # how many times the API was called
    messages: list[dict[str, Any]] = field(default_factory=list)  # the full transcript


# --------------------------------------------------------------------------- exercise 1 ----
def tool_schema_from_model(
    name: str, description: str, model_cls: type[BaseModel]
) -> dict[str, Any]:
    """Build the dict you pass in ``tools=[...]``::

        {"name": ..., "description": ..., "input_schema": {...JSON schema...}}

    ``input_schema`` is ``model_cls.model_json_schema()`` minus the noise: Pydantic adds a
    ``"title"`` string to the model and to every property ("Order Id"). Remove those.

    Careful: a model may have a FIELD called ``title``. In the schema that is a *property*
    (``properties["title"]`` is a dict), not a title keyword (a string). Only drop ``title``
    entries whose value is a ``str``. Recurse into nested dicts and lists (``$defs``, ``items``).

    A blank ``description`` -> ``ValueError``: a tool Claude cannot understand is a tool it will
    misuse.
    """
    raise NotImplementedError("exercise 1: tool_schema_from_model")


# --------------------------------------------------------------------------- exercise 2 ----
def lint_tool(tool: Tool) -> list[str]:
    """Return a list of design problems (empty list = looks good). In this order:

      1. name is not 1-64 letters/digits/``_``/``-``         -> the API rejects it
      2. name is vague ("tool", "run", "do", "execute", "helper", "handler", "process",
         "handle", "action")                                 -> Claude cannot choose by name
      3. description shorter than 30 characters (stripped)   -> say WHAT it does and WHEN to use it
      4. one message per parameter with no description:      ``"parameter 'order_id' has no description"``
         (look at ``tool.args_model.model_json_schema()["properties"]``, in schema order)
      5. ``tool.writes`` is True but the name starts with get_, list_, search_, read_, find_ or
         lookup_                                             -> a read-sounding name on a write tool

    Each problem is one string. The exact wording is yours, but it must mention the offending
    name or parameter (the tests look for it).
    """
    raise NotImplementedError("exercise 2: lint_tool")


# --------------------------------------------------------------------------- exercise 3 ----
def validate_args(model_cls: type[BaseModel], raw: Any) -> BaseModel:
    """Validate what Claude sent (``block.input``) and return the model instance.

    Claude's arguments are JSON written by a model: **untrusted input**, like a form post. On
    failure raise ``ToolArgError`` whose message lists EVERY problem, one per field::

        "city: Field required; days: Input should be a valid integer"

    i.e. ``"<dotted.field.path>: <pydantic message>"`` joined with ``"; "``. For an error with no
    field path (the whole value was wrong) use ``"arguments"`` as the field name. Chain with
    ``raise ... from exc``.

    Why a good message matters: it goes back to Claude as a tool_result, and Claude uses it to
    fix the call. "Invalid input" teaches nothing; "days: Input should be a valid integer" does.
    """
    raise NotImplementedError("exercise 3: validate_args")


# --------------------------------------------------------------------------- exercise 4 ----
class ApprovalGate:
    """A human-in-the-loop checkpoint for tools that change the world.

    ``approver(tool_name, args)`` is whatever asks the human (a CLI prompt, a Slack button, a
    ticket) and returns True/False. (``__init__`` is given.)
    """

    def __init__(self, approver: Callable[[str, dict[str, Any]], bool]) -> None:
        self.approver = approver
        self.log: list[tuple[str, dict[str, Any], bool]] = []  # (tool name, args, allowed)

    def allows(self, tool: Tool, args: dict[str, Any]) -> bool:
        """May this call run?

        * read-only tool (``tool.writes`` is False) -> True, WITHOUT asking anyone
        * write tool -> ask ``self.approver(tool.name, args)`` and return its answer
        * if the approver itself raises ANY exception -> False (**fail closed**: when the
          approval machinery is broken, the answer is no)
        * append ``(tool.name, args, allowed)`` to ``self.log`` for EVERY call, so an audit can
          see what was asked and what was decided
        """
        raise NotImplementedError("exercise 4: ApprovalGate.allows")


# --------------------------------------------------------------------------- exercise 5 ----
def execute_tool_calls(
    blocks: Iterable[Any],
    registry: dict[str, Tool],
    *,
    gate: ApprovalGate | None = None,
) -> list[dict[str, Any]]:
    """Run every ``tool_use`` block and return the ``tool_result`` dicts, in the same order.

    Ignore blocks whose ``type`` is not ``"tool_use"`` (text, thinking...). For each tool_use
    block, do these checks IN ORDER; the first that fails produces an ERROR result and the tool
    does not run::

      1. ``block.name`` not in ``registry``  -> "Unknown tool 'x'. Available tools: a, b"
      2. ``validate_args(tool.args_model, block.input)`` raises ToolArgError
                                              -> "Invalid arguments for 'x': <the message>"
      3. a ``gate`` was given and ``gate.allows(tool, args.model_dump())`` is False
                                              -> "Denied: a human declined 'x'. Do not retry it;
                                                  tell the user what you wanted to do and why."
      4. ``tool.func(args)`` raises any ``Exception`` -> f"{type(exc).__name__}: {exc}"

    A result is ``{"type": "tool_result", "tool_use_id": block.id, "content": <str>}``; error
    results add ``"is_error": True`` (leave the key OUT on success). ``content`` must be a string:
    keep a ``str`` result as is, ``json.dumps(result, default=str)`` anything else.

    One failing tool must never stop the others: you always return one result per tool_use block.
    (This is also where you could run independent calls concurrently; keep results in order.)
    """
    raise NotImplementedError("exercise 5: execute_tool_calls")


# --------------------------------------------------------------------------- exercise 6 ----
def run_agent(
    client: Any,
    question: str,
    tools: list[Tool],
    *,
    max_steps: int = 8,
    system: str | None = None,
    gate: ApprovalGate | None = None,
    model: str = MODEL,
    max_tokens: int = 2048,
) -> AgentResult:
    """The agent loop: call Claude, run the tools it asks for, send the results, repeat.

    Setup: ``max_steps < 1`` -> ValueError. ``registry = {tool.name: tool}``; ``schemas`` from
    ``tool_schema_from_model``; ``messages = [{"role": "user", "content": question}]``.

    Each STEP (at most ``max_steps`` of them) calls ``client.messages.create(model=, max_tokens=,
    tools=schemas, messages=messages)`` -- plus ``system=`` only when one was given -- and then
    appends ``{"role": "assistant", "content": reply.content}`` (the WHOLE block list, never just
    the text) and looks at ``reply.stop_reason``:

      end_turn / stop_sequence -> return AgentResult(answer=<joined text blocks>, stop="done", ...)
      tool_use  -> if this was the LAST allowed step, stop with ``stop="max_steps"`` and answer
                   None WITHOUT running the tools (you could not report their results anyway).
                   Otherwise run ``execute_tool_calls(reply.content, registry, gate=gate)`` and
                   append ONE user message: {"role": "user", "content": results}  (all of them!)
      refusal    -> return stop="refused", answer None
      max_tokens -> return stop="truncated", answer None
      anything else -> raise ValueError (a surprise should be loud)

    ``steps`` is the number of API calls made. ``messages`` in the result is the full transcript.
    """
    raise NotImplementedError("exercise 6: run_agent")


# --------------------------------------------------------------------------- exercise 7 ----
def idempotent(func: Callable[..., Any]) -> Callable[..., Any]:
    """Make a write function safe to call twice with the same arguments.

    Networks retry, models repeat themselves, and humans click twice: "refund order A-1001" must
    not refund twice. The wrapper:

      * builds a key from the arguments:
        ``json.dumps([args, kwargs], sort_keys=True, default=<fn>)`` where ``<fn>`` turns a
        pydantic ``BaseModel`` into ``model_dump()`` and anything else into ``str``
      * first call with a key -> run ``func`` and remember the result
      * same key again -> return the remembered result WITHOUT calling ``func``
      * if ``func`` raises, remember nothing (a failed attempt may be retried) and re-raise
      * keeps the metadata of ``func`` (``functools.wraps``)

    Hint: a closure over a plain ``dict``.
    """
    raise NotImplementedError("exercise 7: idempotent")
