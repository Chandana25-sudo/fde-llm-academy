"""The course map in one place. ``academy list`` / ``academy progress`` read this."""

from __future__ import annotations

from dataclasses import dataclass

from academy.config import ENGAGEMENTS_DIR, MODULES_DIR


@dataclass(frozen=True)
class Module:
    number: int
    slug: str  # folder name under modules/
    title: str
    hours: float  # rough effort for an experienced TS developer
    track: str  # "python" | "llm" | "ship" -- the three phases of the course
    summary: str

    @property
    def path(self):
        return MODULES_DIR / self.slug

    @property
    def label(self) -> str:
        return f"{self.number:02d}"


MODULES: tuple[Module, ...] = (
    Module(
        0,
        "00_setup",
        "Setup & how this course works",
        1,
        "python",
        "uv, the academy CLI, offline vs live mode, how to get API access",
    ),
    Module(
        1,
        "01_python_for_ts_devs",
        "Python for TypeScript developers",
        8,
        "python",
        "syntax, data structures, comprehensions, functions, decorators, gotchas",
    ),
    Module(
        2,
        "02_types_and_pydantic",
        "Types, dataclasses & Pydantic",
        6,
        "python",
        "type hints, dataclasses, enums, Protocols, Pydantic v2 (the zod of Python)",
    ),
    Module(
        3,
        "03_files_errors_cli",
        "Files, errors, logging, config & CLIs",
        6,
        "python",
        "pathlib, JSON/CSV, exceptions, logging, env config, Typer CLIs",
    ),
    Module(
        4,
        "04_http_and_async",
        "HTTP & async Python",
        7,
        "python",
        "httpx, asyncio, gather, semaphores, retries, backoff, timeouts",
    ),
    Module(
        5,
        "05_testing",
        "Testing with pytest",
        5,
        "python",
        "fixtures, parametrize, monkeypatch, mocking HTTP, coverage",
    ),
    Module(
        6,
        "06_data_and_sql",
        "Messy customer data & SQL",
        6,
        "python",
        "CSV/JSON cleanup, validation, sqlite3, idempotent loads",
    ),
    Module(
        7,
        "07_claude_api_basics",
        "Claude API basics",
        6,
        "llm",
        "messages, content blocks, streaming, usage, errors, multi-turn",
    ),
    Module(
        8,
        "08_prompting_and_structured_output",
        "Prompting & structured output",
        7,
        "llm",
        "prompt structure, XML tags, few-shot, JSON schema, Pydantic parse, validation",
    ),
    Module(
        9,
        "09_tool_use_and_agents",
        "Tool use & agents",
        8,
        "llm",
        "tool schemas, the agent loop, parallel tools, guardrails, human-in-the-loop",
    ),
    Module(
        10,
        "10_rag",
        "Retrieval-augmented generation (RAG)",
        8,
        "llm",
        "chunking, BM25, embeddings & cosine search, citations, grounding",
    ),
    Module(
        11,
        "11_evals",
        "Evals",
        6,
        "llm",
        "datasets, graders, LLM-as-judge, metrics, regression gates",
    ),
    Module(
        12,
        "12_production_llm",
        "Production LLM engineering",
        8,
        "ship",
        "cost, caching, reliability, observability, safety, prompt injection",
    ),
    Module(
        13,
        "13_mcp",
        "Model Context Protocol (MCP)",
        5,
        "ship",
        "build an MCP server that exposes customer systems as tools",
    ),
    Module(
        14,
        "14_serving_and_deploy",
        "Serving & deploying",
        8,
        "ship",
        "FastAPI, SSE streaming, auth, Docker, CI, rollout",
    ),
)


@dataclass(frozen=True)
class Engagement:
    number: int
    slug: str
    title: str
    hours: float
    summary: str

    @property
    def path(self):
        return ENGAGEMENTS_DIR / self.slug


ENGAGEMENTS: tuple[Engagement, ...] = (
    Engagement(
        1,
        "01_support_triage",
        "Support-ticket triage copilot",
        14,
        "the full FDE lifecycle: discovery -> scope -> build -> eval -> deploy -> hand off",
    ),
    Engagement(
        2,
        "02_invoice_extraction",
        "Invoice extraction pipeline",
        8,
        "messy documents -> validated structured data, field-level evals",
    ),
    Engagement(
        3,
        "03_policy_qa",
        "Policy Q&A with citations (RAG)",
        8,
        "grounded answers, refusing out-of-scope questions, measuring faithfulness",
    ),
)


def find_module(query: str) -> Module | None:
    """Look a module up by number ("7", "07") or by any part of its slug ("rag")."""
    q = query.strip().lower()
    if q.isdigit():
        n = int(q)
        return next((m for m in MODULES if m.number == n), None)
    return next((m for m in MODULES if q in m.slug), None)
