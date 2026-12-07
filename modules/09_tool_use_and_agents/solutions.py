"""Module 09 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare.

The three ideas behind every function here:
  * Claude only ASKS. Your code runs the tool, so your code is where the guardrails live.
  * Everything Claude sends (tool names, arguments) is untrusted input: validate it.
  * Failures go BACK to Claude as ``is_error`` results, so it can recover instead of the loop dying.
"""

from __future__ import annotations

import functools
import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ValidationError

from academy.config import MODEL


# ----------------------------------------------------------------------- given: shared pieces ----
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
def _strip_titles(node: Any) -> Any:
    """Remove schema ``title`` keywords (string values) but keep PROPERTIES named "title"."""
    if isinstance(node, dict):
        return {
            key: _strip_titles(value)
            for key, value in node.items()
            if not (key == "title" and isinstance(value, str))
        }
    if isinstance(node, list):
        return [_strip_titles(item) for item in node]
    return node


def tool_schema_from_model(
    name: str, description: str, model_cls: type[BaseModel]
) -> dict[str, Any]:
    """The dict you pass in ``tools=[...]``: name, description, and a JSON schema."""
    if not description or not description.strip():
        raise ValueError(f"tool {name!r} needs a description: Claude decides from it")
    return {
        "name": name,
        "description": description.strip(),
        "input_schema": _strip_titles(model_cls.model_json_schema()),
    }


# --------------------------------------------------------------------------- exercise 2 ----
_VALID_NAME = re.compile(r"[A-Za-z0-9_-]{1,64}")
_VAGUE_NAMES = {"tool", "run", "do", "execute", "helper", "handler", "process", "handle", "action"}
_READ_PREFIXES = ("get_", "list_", "search_", "read_", "find_", "lookup_")


def lint_tool(tool: Tool) -> list[str]:
    """Design problems in a tool definition (empty list = looks good)."""
    problems: list[str] = []
    if not _VALID_NAME.fullmatch(tool.name):
        problems.append(f"name {tool.name!r} must be 1-64 letters, digits, '_' or '-'")
    if tool.name.lower() in _VAGUE_NAMES:
        problems.append(f"name {tool.name!r} is too vague: say what the tool does")
    if len(tool.description.strip()) < 30:
        problems.append(
            f"description of {tool.name!r} is too short: say what it does and WHEN to use it"
        )
    properties = tool.args_model.model_json_schema().get("properties", {})
    for param, spec in properties.items():
        if not spec.get("description"):
            problems.append(f"parameter '{param}' has no description")
    if tool.writes and tool.name.startswith(_READ_PREFIXES):
        problems.append(f"name {tool.name!r} sounds read-only but the tool writes")
    return problems


# --------------------------------------------------------------------------- exercise 3 ----
def validate_args(model_cls: type[BaseModel], raw: Any) -> BaseModel:
    """Validate Claude's arguments; on failure, explain EVERY problem so Claude can fix the call."""
    try:
        return model_cls.model_validate(raw)
    except ValidationError as exc:
        problems = [
            f"{'.'.join(str(part) for part in err['loc']) or 'arguments'}: {err['msg']}"
            for err in exc.errors()
        ]
        raise ToolArgError("; ".join(problems)) from exc


# --------------------------------------------------------------------------- exercise 4 ----
class ApprovalGate:
    """A human-in-the-loop checkpoint for tools that change the world."""

    def __init__(self, approver: Callable[[str, dict[str, Any]], bool]) -> None:
        self.approver = approver
        self.log: list[tuple[str, dict[str, Any], bool]] = []  # (tool name, args, allowed)

    def allows(self, tool: Tool, args: dict[str, Any]) -> bool:
        if not tool.writes:
            allowed = True  # reading is safe by default: do not nag the human
        else:
            try:
                allowed = bool(self.approver(tool.name, args))
            except Exception:
                allowed = False  # fail closed: a broken approval path means "no"
        self.log.append((tool.name, args, allowed))
        return allowed


# --------------------------------------------------------------------------- exercise 5 ----
def _error_result(block: Any, text: str) -> dict[str, Any]:
    return {"type": "tool_result", "tool_use_id": block.id, "content": text, "is_error": True}


def execute_tool_calls(
    blocks: Iterable[Any],
    registry: dict[str, Tool],
    *,
    gate: ApprovalGate | None = None,
) -> list[dict[str, Any]]:
    """Run every tool_use block; failures become is_error results, never exceptions."""
    results: list[dict[str, Any]] = []
    for block in blocks:
        if block.type != "tool_use":
            continue
        tool = registry.get(block.name)
        if tool is None:  # Claude can ask for a tool that does not exist (or is not allowed)
            available = ", ".join(registry) or "none"
            results.append(
                _error_result(block, f"Unknown tool '{block.name}'. Available tools: {available}")
            )
            continue
        try:
            args = validate_args(tool.args_model, block.input)
        except ToolArgError as exc:
            results.append(_error_result(block, f"Invalid arguments for '{tool.name}': {exc}"))
            continue
        if gate is not None and not gate.allows(tool, args.model_dump()):
            results.append(
                _error_result(
                    block,
                    f"Denied: a human declined '{tool.name}'. Do not retry it; "
                    "tell the user what you wanted to do and why.",
                )
            )
            continue
        try:
            output = tool.func(args)
        except Exception as exc:  # one broken tool must not take the whole loop down
            results.append(_error_result(block, f"{type(exc).__name__}: {exc}"))
            continue
        content = output if isinstance(output, str) else json.dumps(output, default=str)
        results.append({"type": "tool_result", "tool_use_id": block.id, "content": content})
    return results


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
    """The agent loop, with a hard cap so a confused model cannot run (and bill) forever."""
    if max_steps < 1:
        raise ValueError("max_steps must be at least 1")
    registry = {tool.name: tool for tool in tools}
    schemas = [tool_schema_from_model(t.name, t.description, t.args_model) for t in tools]
    messages: list[dict[str, Any]] = [{"role": "user", "content": question}]
    extra: dict[str, Any] = {"system": system} if system else {}  # never send system=None

    for step in range(1, max_steps + 1):
        reply = client.messages.create(
            model=model, max_tokens=max_tokens, tools=schemas, messages=messages, **extra
        )
        # Keep the WHOLE block list: tool_use blocks must be in history for the results to match.
        messages.append({"role": "assistant", "content": reply.content})

        if reply.stop_reason in ("end_turn", "stop_sequence"):
            text = "".join(b.text for b in reply.content if b.type == "text")
            return AgentResult(answer=text, stop="done", steps=step, messages=messages)
        if reply.stop_reason == "tool_use":
            if step == max_steps:
                # Out of budget. Do NOT run side effects whose results we can never report.
                return AgentResult(answer=None, stop="max_steps", steps=step, messages=messages)
            results = execute_tool_calls(reply.content, registry, gate=gate)
            # ALL results in ONE user message (splitting them teaches Claude to stop going parallel).
            messages.append({"role": "user", "content": results})
            continue
        if reply.stop_reason == "refusal":
            return AgentResult(answer=None, stop="refused", steps=step, messages=messages)
        if reply.stop_reason == "max_tokens":
            return AgentResult(answer=None, stop="truncated", steps=step, messages=messages)
        raise ValueError(f"unexpected stop_reason: {reply.stop_reason!r}")
    raise AssertionError("unreachable: the loop returns on every path")  # pragma: no cover


# --------------------------------------------------------------------------- exercise 7 ----
def _json_default(obj: Any) -> Any:
    return obj.model_dump() if isinstance(obj, BaseModel) else str(obj)


def idempotent(func: Callable[..., Any]) -> Callable[..., Any]:
    """Repeat a call with the same arguments and get the SAME result, without repeating the effect."""
    done: dict[str, Any] = {}

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        key = json.dumps([args, kwargs], sort_keys=True, default=_json_default)
        if key in done:
            return done[key]
        result = func(*args, **kwargs)  # if this raises, nothing is remembered
        done[key] = result
        return result

    return wrapper
