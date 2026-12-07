# Module 00 · Setup & how this course works

> **Phase:** Python  ·  **Time:** ~1 h  ·  **Needs:** a terminal and git  ·  **API key:** not required

## 🎯 By the end of this module you can

- run the course on your own laptop, and know it is healthy (`academy doctor`)
- explain the four-step learning loop every module uses
- switch between **offline** (free, instant) and **live** (real Claude) mode
- find your way around the repo and the `academy` command

> [!NOTE]
> **Why an FDE cares:** on a customer's laptop or inside their network you will set up a project
> from scratch, under time pressure, with a stranger watching. A reproducible setup
> (`uv sync` → `doctor` → first run) is a habit you will reuse in every engagement.

---

## 1. What you are building toward

The course has three phases of coding, a set of capstone engagements, and the **non-code half of
the job** in [`fde/`](../../fde/README.md) — because an FDE who can only code is half an FDE.

```mermaid
flowchart LR
    subgraph P["Phase 1 · Python"]
        M1["01 Python for TS devs"] --> M2["02 Types and Pydantic"] --> M3["03 Files, errors, CLI"]
        M3 --> M4["04 HTTP and async"] --> M5["05 Testing"] --> M6["06 Data and SQL"]
    end
    subgraph L["Phase 2 · LLM"]
        M7["07 Claude API"] --> M8["08 Prompting and structure"] --> M9["09 Tools and agents"]
        M9 --> M10["10 RAG"] --> M11["11 Evals"]
    end
    subgraph S["Phase 3 · Ship"]
        M12["12 Production"] --> M13["13 MCP"] --> M14["14 Serving and deploy"]
    end
    P --> L --> S --> E["Engagements<br/>play the FDE"]
    F["fde/ · the job itself"] -.-> E
```

Already comfortable with Python? Skim phase 1 and start at **07**. Never touched an LLM API? Do
07 → 08 → 09 in order; they are the heart of the course.

## 2. Install and check

You need [`uv`](https://docs.astral.sh/uv/) (a fast Python + dependency manager — think `pnpm` for
Python). It also downloads the right Python version for you.

```bash
brew install uv                  # macOS. Other systems: https://docs.astral.sh/uv/getting-started/installation/
git clone <your-repo-url> fde-llm-academy && cd fde-llm-academy
uv sync                          # creates .venv and installs everything (like `pnpm install`)
uv run academy doctor            # green checks = ready
uv run python modules/00_setup/lesson_00_hello_academy.py
```

A fresh-laptop walkthrough with troubleshooting lives in [`docs/setup-new-laptop.md`](../../docs/setup-new-laptop.md).

> [!TIP]
> `uv run <command>` runs a command inside the project's virtual environment — the equivalent of
> `npx` / `pnpm exec`. You never need to "activate" anything.

## 3. The learning loop

Every module is the same four-step loop. Watch it once:

![The learning loop](assets/m00-learning-loop.svg)

1. **Read** the lecture (`README.md`): diagrams first, then the words.
2. **Run** the lesson scripts (`lesson_*.py`) and read their output.
3. **Implement** the stubs in `exercises.py`.
4. **Test** with `uv run academy test N`. Red until you are right; fix the first failure, repeat.
   Then compare with `solutions.py`, take the checkpoint quiz, and move on.

## 4. Offline vs live

Everything in this course runs **without an API key**. Lessons replay hand-written responses that
have the *real shape* of Claude's replies, and all exercise tests use a fake client. If you do add
credentials, the very same lessons call the real API.

![Offline versus live mode](assets/m00-offline-vs-live.svg)

| | Offline (default without credentials) | Live |
|---|---|---|
| Cost | free | small cost per call |
| Output | identical every run | varies run to run |
| Good for | learning the *shape*, tests, CI | seeing real behaviour, evals, demos |
| Switch | `ACADEMY_MODE=offline` | `ACADEMY_MODE=live` (needs credentials) |

To get live access, see [`docs/api-access.md`](../../docs/api-access.md). Never paste a key into a
file you might commit: use environment variables or a git-ignored `.env`.

## 5. A tour of the repo

```mermaid
mindmap
  root((fde-llm-academy))
    modules
      "00 to 14, one folder per topic"
      "README = the lecture"
      "exercises.py = you write"
      "solutions.py = answers"
    engagements
      "3 capstone customer projects"
    fde
      "the non-code half of the job"
      "templates and roleplay"
    docs
      "setup, roadmap, glossary, GitHub"
    src/academy
      "the academy command"
      "fakes and diagram builder"
    scripts
      "course verifier"
```

## 6. Your `academy` command

| Command | What it does |
|---|---|
| `uv run academy doctor` | checks Python, packages, credentials, mode |
| `uv run academy list` | the course map |
| `uv run academy test 7` | runs module 7's exercise tests (also `test rag`) |
| `uv run academy progress` | scoreboard across all modules |
| `uv run academy roleplay` | practise a customer discovery call |
| `make solutions` | proves the reference answers pass every test |
| `make verify` | what CI runs: the whole course is healthy |

## 7. Keep a study log

Create a `notes/` folder (git-ignored if you prefer it private) and after each module write three
lines: *what clicked*, *what I got wrong*, *how I would explain it to a customer*. The third line
is the one that makes you good at this job.

## ✅ Checkpoint

<details>
<summary><b>1.</b> What does <code>uv run academy test 7</code> do, and what does a failing test mean?</summary>

It runs the exercise tests for module 7 against **your** `exercises.py`. A failure means a stub is
unfinished or wrong — read the first failure's message, fix it, run again.
</details>

<details>
<summary><b>2.</b> You have no API key. Can you finish the whole course?</summary>

Yes. Lessons replay example responses and tests use fakes. A key only adds real, varying output.
</details>

<details>
<summary><b>3.</b> Where do you look for the reference answer, and when should you?</summary>

`solutions.py` in the same module folder — *after* you have tried, to compare approaches.
</details>

## ➡ Next

New to Python? [Module 01 · Python for TypeScript developers](../01_python_for_ts_devs/README.md).
Already fluent? Jump to [Module 07 · Claude API basics](../07_claude_api_basics/README.md).
