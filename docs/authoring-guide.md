# Authoring guide — how a module is built

This is the contract every module follows, so the whole course feels like one course. The
**reference module is [`modules/07_claude_api_basics/`](../modules/07_claude_api_basics/)** — when
in doubt, copy its shape. Read its `README.md` (the lecture), `diagrams.py`, one `lesson_*.py`,
`exercises.py`, `solutions.py` and `test_exercises.py` before writing anything.

## 1. The audience (write for them)

An **experienced software engineer, strong in TypeScript/JavaScript, new to Python and new to
LLM work**, who is training for a **Forward Deployed Engineer (FDE)** role: embedded with
customers, building and shipping LLM solutions in *their* environment, then handing them off.

So every module should:
- **map to TypeScript** where it helps ("`pydantic` is the zod of Python", "`with` ≈ try/finally")
- explain **why an FDE cares** (a "Why an FDE cares" callout near the top, "FDE field notes" at the end)
- be **hands-on**: the reader runs something within the first 10 minutes
- use **fictional customers** ("Acme", "Globex") and fake data. Never real people, companies or emails.

## 2. A module is these files

```
modules/NN_slug/
├── README.md            the LECTURE (diagrams, explanation, run instructions, quiz)
├── diagrams.py          animated-diagram specs  ->  assets/*.svg   (generated; commit the SVGs)
├── assets/              generated SVGs (do not hand-edit)
├── lesson_01_*.py       runnable demo scripts (2-5 per module) -- they TEACH by output
├── exercises.py         stubs the learner implements (raise NotImplementedError)
├── solutions.py         reference answers (same public names as exercises.py)
└── test_exercises.py    pytest tests using the `ex` fixture (see conftest.py)
```

Some modules are reading-only (e.g. `00_setup`): README + lessons, no exercises/solutions/tests.
`exercises.py`, `solutions.py`, `test_exercises.py` **come as a set** (the verifier enforces it).

## 3. The lecture README — required shape

Copy module 07's skeleton. In this order:

1. `# Module NN · Title` and a one-line badge row: phase, time, prerequisites, "API key: not required"
2. **🎯 By the end of this module you can** — 4–7 concrete, testable abilities
3. A `> [!NOTE]` **Why an FDE cares** callout (a real on-the-job scene, not a platitude)
4. **Numbered concept sections** (`## 1. …`). Each = short explanation + a visual + a tiny code sample.
   Use **at least two animated diagrams and two Mermaid diagrams per module** where the content
   allows; a visual per major concept beats a long paragraph.
5. A **"Things that changed / common traps"** section when old tutorials would mislead
6. **🧪 Run the lessons** — a table of exact commands (`uv run python modules/NN_slug/lesson_01_….py`)
   and what the reader will *see*
7. **🛠 Your exercises** — a table mapping each exercise to what it teaches, and the command
   `uv run academy test N`
8. **✅ Checkpoint** — 4–6 questions, answers hidden in `<details><summary>` blocks (verifier needs
   the word *Checkpoint*)
9. **🧭 FDE field notes** — 4–6 bullets of hard-won practical advice
10. **➡ Next** — link to the next module's README (relative link)

Use GitHub alerts (`> [!NOTE]`, `> [!TIP]`, `> [!WARNING]`, `> [!IMPORTANT]`) sparingly but
deliberately. Keep paragraphs short. Prefer a table or a diagram to three paragraphs of prose.

## 4. Diagrams — two kinds, use both

### Mermaid (static, great for structure) — written inline in the README

````markdown
```mermaid
flowchart LR
    A["Your code"] --> B{"stop_reason?"}
    B -->|end_turn| C["done"]
```
````

Rules that avoid red error boxes on GitHub: **always put node labels in double quotes**
(`A["text (with parens)"]`), use `<br/>` for line breaks, no raw `(` `)` `[` `]` `{` `}` `:` or `|`
inside unquoted labels, one statement per line. Good kinds: `flowchart`, `sequenceDiagram`,
`stateDiagram-v2`, `graph`, `timeline`, `mindmap`, `classDiagram`, `erDiagram`.
**Check them:** `node tools/mermaid-check/check.mjs` (or `make mermaid`; needs node) — it fails on any block that does not parse. On a fresh clone run `make mermaid` once; it installs the checker.

### Animated SVG (looping, step-by-step, with captions) — described in `diagrams.py`

```python
from academy.diagrams import Flow, Go, Node, Pulse  # boxes + travelling dot
from academy.diagrams import Sequence, Actor, Msg, Note  # lifelines + messages
from academy.diagrams import Chips, Chip, Row  # items popping in one by one
from academy.diagrams import Stack, Layer  # layers building bottom-up

DIAGRAMS = [
    Flow(
        name="m09-agent-loop",  # globally unique; prefix with the module number
        title="The agent loop",
        subtitle="one line of context",
        nodes=[
            Node("claude", "Claude", 0, 0.5, "violet", sub="messages.create"),
            Node("app", "Your code", 1.5, 0.5, "sky"),
            Node("tool", "Your tool", 3, 0.5, "amber"),
        ],
        steps=[
            Go("app", "claude", "Caption <= 2 lines, tells the story.", label="messages"),
            Pulse("claude", "A node lights up with no movement."),
            Go("claude", "app", "...", label="tool_use", dashed=True),
        ],
    ),
]
```

- Build: `uv run python scripts/build_diagrams.py --only NN_slug` (also refreshes `docs/animations.md`).
- **Look at what you made:** `uv run python scripts/preview_diagram.py <name> --at 3 9 14`
  writes PNGs; open them with the Read tool. Check at 2+ moments: text not overlapping, nothing
  clipped, arrows not crossing boxes.
- Colours: `sky teal green amber rose violet slate`. Convention: **you/your code = sky**,
  **Claude/the model = violet**, **tools/external systems = amber**, **data/stores = teal**,
  **good/ok = green**, **errors/risks = rose**.
- Positions are grid cells: `Node(id, label, col, row, color)`; fractions are fine. `col_w=`
  / `row_h=` set the spacing. Keep diagrams ≤ ~980px wide (the builder refuses wider).
- The builder **rejects** arrows that pass through a box and overlapping labels. Parallel arrows
  between the same two boxes are separated automatically.
- Captions: ≤ 2 lines, plain language, present tense, numbered by the animation itself.
- In the README, embed with `![alt text](assets/<name>.svg)` and add the **same story as a
  numbered list underneath** (so it still reads without the animation).
- **Commit the generated `assets/*.svg`.** The verifier fails if they are stale.

## 5. Code conventions

**Lessons (`lesson_*.py`)** — a script that teaches by its output.
- Pattern: `CANNED = [text_message(...)]`, `client = lesson_client(CANNED)`, `header()`, `step()`,
  `note()`, `show()`, finish with `if __name__ == "__main__": run(main)`.
- **Must run to completion offline**: `ACADEMY_MODE=offline uv run python <file>`. In offline mode
  `lesson_client` returns a `FakeAnthropic` replaying `CANNED`; hand-write responses that have the
  real *shape*. Use `mock_api(...)` (real SDK, fake network) when the lesson is about the SDK itself.
- Same code path must also work live. Never hard-code a key. Import the model from `academy.config`.
- Keep each lesson under ~100 lines and about one idea. Lessons that need a real network or
  credentials put `# academy: skip-verify` in the first 10 lines (rare; justify it).

**Exercises (`exercises.py`)**
- Stubs `raise NotImplementedError("exercise N: name")`. Rich docstring: contract, edge cases, hint.
- **Take the client as the first argument**; never construct one inside. Tests inject `FakeAnthropic`.
- Order from easy to hard; later ones may reuse earlier ones. 5–8 exercises per module.
- Anything the learner should NOT have to write (dataclasses, constants, helpers) is given complete.

**Solutions (`solutions.py`)** — same public functions/classes as `exercises.py` (the verifier diffs
the names); idiomatic, commented where a *why* is non-obvious.

**Tests (`test_exercises.py`)**
- Use the `ex` fixture (`def test_x(ex): ex.my_function(...)`). It loads `exercises.py`, or
  `solutions.py` when `ACADEMY_SOLUTIONS=1`.
- **Every test must FAIL against the stub** and **PASS against the solution** (`make verify` checks both).
- No network, no sleeping, no randomness. Use `academy.fakes` (`FakeAnthropic`, `text_message`,
  `tool_use_message`, `api_error`, `mock_api`, `message_json`, `error_response`, `sse_response`).
- Test behaviour and edge cases (empty input, errors, ordering), with failure messages that teach
  (`assert x, "do not send system=None; leave the key out"`).

**Style:** `ruff` (line length 100), type hints everywhere, `from __future__ import annotations`.

## 6. API facts you may rely on (verified against anthropic SDK 2.17.0)

Models (exact IDs, never add date suffixes): `claude-opus-5-5` (default, $4/$20 per M tokens),
`claude-sonnet-5-5` ($2/$10), `claude-haiku-5-5` ($0.10/$0.50). Import from `academy.config`.

- Current models **do not accept** `temperature`, `top_p`, `top_k` (not even parameters of
  `messages.create`), assistant **prefill** (400), or `thinking={"type":"enabled","budget_tokens":N}`.
  Thinking is adaptive; depth is steered with `output_config={"effort": "low"|"medium"|"high"|...}`
  (Opus 5.5 defaults to `medium`).
- `response.content` is a **list of blocks** (`text`, `thinking`, `tool_use`, ...). Never `content[0].text`.
- `stop_reason`: `end_turn`, `max_tokens`, `stop_sequence`, `tool_use`, `pause_turn`, `refusal`.
- Forced `tool_choice` of type `any`/`tool` is a **400** on the newest models; use `auto` + a clear
  instruction, `strict: true` on the tool, or structured outputs.
- Structured outputs: `client.messages.parse(..., output_format=PydanticModel)` returns a parsed object.
- The SDK **retries** 408/409/429/5xx + network errors twice by default. Don't write a retry loop.
- `anthropic` 2.x runs on `httpx2` (use `import httpx2` when you build HTTP mocks).
- There is **no Anthropic embeddings endpoint**: teach retrieval with BM25 / TF-IDF and with a toy
  embedding (hashing / bag-of-words vectors + cosine), and name hosted embedding providers as an
  external choice. Do not invent an embeddings API call.

**Never guess an SDK signature.** Check the installed package:
`uv run python -c "import anthropic, inspect; print(inspect.signature(anthropic.Anthropic(api_key='x').messages.create))"`.
If the Claude Code `claude-api` skill is available to you, load it for current API details.

## 7. Hard boundaries

- **Do not make live API calls.** The environment has no credentials; always `ACADEMY_MODE=offline`.
  Never run a lesson in live mode, never read or print `.env`/environment secrets.
- **Do not edit shared files**: `pyproject.toml`, `uv.lock`, `conftest.py`, `Makefile`,
  `src/academy/*`, `scripts/*`, `docs/authoring-guide.md`, `src/academy/catalog.py`. If you need
  a change there, say so in your final report instead. Only add files inside your own module /
  folder (plus your own `diagrams.py` and generated `assets/`). Do not add dependencies.
- **Modules are self-contained.** Never import from another module's `exercises.py` or
  `solutions.py` (the first is a stub until the learner fills it in). Share only `academy.*`
  (config, fakes, runner, llm, diagrams). Small helpers you need twice: copy them (given, complete).
- **Do not run `git commit`/`git push`/`git init`.** The learner publishes this repo themselves.
- **Privacy:** no real names, emails, employers, API keys or internal URLs anywhere.
- Offline and deterministic: no `time.sleep` > 0.1s, no network, no reliance on wall-clock time.

## 8. Your definition of done (run all of these, fix until clean)

```bash
uv run ruff format modules/NN_slug && uv run ruff check modules/NN_slug
ACADEMY_SOLUTIONS=1 uv run pytest modules/NN_slug -q      # ALL pass
uv run pytest modules/NN_slug -q                           # ALL fail (stubs)
for f in modules/NN_slug/lesson_*.py; do ACADEMY_MODE=offline uv run python $f >/dev/null || echo "FAILED $f"; done
uv run python scripts/build_diagrams.py --only NN_slug     # builds with no error (use the full folder name)
uv run python scripts/preview_diagram.py <name> --at 4 12  # LOOK at each new animation
node tools/mermaid-check/check.mjs                         # Mermaid blocks parse (deps are pre-installed; do NOT run npm install)
uv run python scripts/verify_course.py                     # whole-course gate (a broken link to a
                                                           # sibling module that another author is still
                                                           # writing is expected -- ignore only those)
```

Finish with a short report: files written, anything you could not verify, any shared-file change
you need from the maintainer, and any API fact you were unsure about.
