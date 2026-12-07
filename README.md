# FDE LLM Academy

**A hands-on course for becoming a Forward Deployed Engineer (FDE) who builds with LLMs.**
Python for TypeScript developers → the Claude API → agents, RAG and evals → shipping to a customer —
plus the *non-code* half of the job. Every lecture has animated diagrams. Everything runs offline.

![The journey from TypeScript developer to FDE](docs/assets/home-journey.svg)

1. Python first: the language, types, async, tests and messy data.
2. Then the LLM core: API, prompting, tools and agents, RAG, evals.
3. Then production: cost, reliability, MCP, serving. Now you can ship.
4. Alongside it all, `fde/` teaches discovery, scoping and handoff.
5. Three simulated customer projects tie everything together.

---

## What is a Forward Deployed Engineer?

An FDE is a software engineer who works **embedded with customers**: you sit close to their problem,
build the solution that works in *their* world (their data, their security rules, their systems),
ship it, and bring what you learned back to the product team. Part engineer, part consultant, part
product person.

| You are responsible for | In practice |
|---|---|
| **Understanding the problem** | discovery calls, mapping the real workflow, finding the data, defining a measurable success metric |
| **Scoping** | what we will and will *not* build; a one-page plan the customer signs off on |
| **Building** | working prototypes in days, then production-grade code: LLM calls, tools, retrieval, integrations |
| **Proving it works** | evals, error analysis, cost and latency numbers instead of "it seems good" |
| **Deploying** | in the customer's environment: networks, SSO, secrets, monitoring, runbooks |
| **Handing off** | docs, training, success criteria, so it survives after you leave |
| **Feeding back** | turning field lessons into product bugs, features and patterns |

**The skills, in one table** (the full map with a self-assessment rubric is in
[`fde/03-skills-map.md`](fde/03-skills-map.md)):

| Technical (the modules teach these) | Human (the `fde/` guides teach these) |
|---|---|
| Python + TypeScript, HTTP/async, SQL and data cleanup | running a discovery call |
| Claude API, prompting, structured output | scoping and saying no |
| tool use, agents, MCP | writing for executives and for engineers |
| RAG, evals, cost control, observability | delivering bad news, managing LLM non-determinism |
| FastAPI, Docker, CI, deployment | security reviews, handoff, enablement |

Start here → [`fde/README.md`](fde/README.md) and [`fde/01-what-is-an-fde.md`](fde/01-what-is-an-fde.md).

## How you learn here

Every module is the same loop: **read the lecture → run the lessons → implement the exercises →
run the tests**. The tests are your progress bar, and they never need an API key.

```mermaid
flowchart LR
    A["Read the lecture<br/>README.md"] --> B["Run the lessons<br/>lesson_*.py"]
    B --> C["Implement<br/>exercises.py"]
    C --> D{"Tests pass?"}
    D -->|no| C
    D -->|yes| E["Compare with<br/>solutions.py"]
    E --> F["Checkpoint quiz,<br/>next module"]
```

## Quick start

```bash
brew install uv                 # macOS; other systems: see docs/setup-new-laptop.md
git clone <your-repo-url> fde-llm-academy && cd fde-llm-academy
uv sync                         # install everything
uv run academy doctor           # green = ready
uv run academy list             # the course map
```

Then open [`modules/00_setup/README.md`](modules/00_setup/README.md) and follow [`ROADMAP.md`](ROADMAP.md).

## The course map

| # | Module | Hours | You will learn |
|---|---|---:|---|
| 00 | [Setup & how this works](modules/00_setup/README.md) | 1 | uv, the `academy` CLI, offline vs live |
| 01 | [Python for TypeScript developers](modules/01_python_for_ts_devs/README.md) | 8 | syntax, data structures, comprehensions, decorators, gotchas |
| 02 | [Types, dataclasses & Pydantic](modules/02_types_and_pydantic/README.md) | 6 | type hints, Pydantic v2 (the zod of Python) |
| 03 | [Files, errors, logging, config & CLIs](modules/03_files_errors_cli/README.md) | 6 | pathlib, JSON/CSV, exceptions, logging, Typer |
| 04 | [HTTP & async Python](modules/04_http_and_async/README.md) | 7 | httpx, asyncio, concurrency limits, retries, backoff |
| 05 | [Testing with pytest](modules/05_testing/README.md) | 5 | fixtures, parametrize, mocking, testing LLM code |
| 06 | [Messy customer data & SQL](modules/06_data_and_sql/README.md) | 6 | cleanup, validation, sqlite3, idempotent loads |
| 07 | [Claude API basics](modules/07_claude_api_basics/README.md) | 6 | messages, content blocks, streaming, usage, errors |
| 08 | [Prompting & structured output](modules/08_prompting_and_structured_output/README.md) | 7 | prompt structure, few-shot, JSON schema, validation |
| 09 | [Tool use & agents](modules/09_tool_use_and_agents/README.md) | 8 | the agent loop, parallel tools, guardrails, approvals |
| 10 | [RAG](modules/10_rag/README.md) | 8 | chunking, BM25, embeddings, citations, grounding |
| 11 | [Evals](modules/11_evals/README.md) | 6 | datasets, graders, LLM-as-judge, regression gates |
| 12 | [Production LLM engineering](modules/12_production_llm/README.md) | 8 | cost, caching, reliability, observability, safety |
| 13 | [MCP](modules/13_mcp/README.md) | 5 | build an MCP server over a customer system |
| 14 | [Serving & deploying](modules/14_serving_and_deploy/README.md) | 8 | FastAPI, SSE streaming, auth, Docker, CI, rollout |

**Engagements** — capstones where you play the FDE end to end:

| # | Engagement | Hours | Practises |
|---|---|---:|---|
| 1 | [Support-ticket triage copilot](engagements/01_support_triage/README.md) | 14 | the full lifecycle: discovery → scope → build → eval → deploy → hand off |
| 2 | [Invoice extraction pipeline](engagements/02_invoice_extraction/README.md) | 8 | messy documents → validated structured data, field-level evals |
| 3 | [Policy Q&A with citations](engagements/03_policy_qa/README.md) | 8 | RAG, grounded answers, refusing out-of-scope questions |

**The job itself** — [`fde/`](fde/README.md): role guide, engagement lifecycle, skills map,
discovery and scoping, stakeholder communication, security reviews, customer-environment
deployment, handoff, templates, and a customer **roleplay simulator** (`uv run academy roleplay`).

## Learn visually

- Each lecture embeds **animated diagrams** that loop with a caption per step.
- [`docs/animations.md`](docs/animations.md) gathers every animation on one page — ideal for revision.
- Mermaid diagrams render natively on GitHub.

## Docs

| | |
|---|---|
| [`ROADMAP.md`](ROADMAP.md) | a week-by-week plan (12-week and fast-track) |
| [`docs/how-to-study.md`](docs/how-to-study.md) | how to get the most out of this repo, including using an AI tutor well |
| [`docs/setup-new-laptop.md`](docs/setup-new-laptop.md) | install and troubleshoot |
| [`docs/api-access.md`](docs/api-access.md) | how to get live Claude access (optional) |
| [`docs/github-publishing.md`](docs/github-publishing.md) | put this on your personal GitHub and study from it |
| [`docs/glossary.md`](docs/glossary.md) | every term, in plain words |
| [`docs/authoring-guide.md`](docs/authoring-guide.md) | how a module is built (to extend the course) |

## For contributors

`make help` lists every task. `make verify` is what CI runs: solutions pass, stubs fail, lessons run
offline, diagrams are current, links resolve.
