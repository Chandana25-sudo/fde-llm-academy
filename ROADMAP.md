# Roadmap

~**95 hours** of modules + **30 hours** of engagements + **~10 hours** reading `fde/`.
Pick the track that matches where you are, and tick things off in your own `notes/` as you go.

```mermaid
gantt
    title 12-week plan at ~10 hours a week
    dateFormat  YYYY-MM-DD
    axisFormat  Wk %W
    section Python
    00 Setup + 01 Python for TS devs     :a1, 2026-01-05, 7d
    02 Types and Pydantic + 03 Files, errors, CLI :a2, after a1, 7d
    04 HTTP and async + 05 Testing       :a3, after a2, 7d
    06 Data and SQL                      :a4, after a3, 7d
    section LLM
    07 Claude API + 08 Prompting         :b1, after a4, 7d
    09 Tools and agents                  :b2, after b1, 7d
    10 RAG                               :b3, after b2, 7d
    11 Evals                             :b4, after b3, 7d
    section Ship
    12 Production LLM                    :c1, after b4, 7d
    13 MCP + 14 Serving and deploy       :c2, after c1, 14d
    section Capstone
    Engagements 01 to 03                 :d1, after c2, 14d
```

## Track A — the 12-week plan (new to Python and LLMs)

| Week | Work | Hours | `fde/` reading |
|---:|---|---:|---|
| 1 | 00 Setup, 01 Python for TS devs | 9 | [01 · What is an FDE](fde/01-what-is-an-fde.md) |
| 2 | 02 Types & Pydantic, 03 Files/errors/CLI | 12 | [03 · Skills map](fde/03-skills-map.md) (self-assess now) |
| 3 | 04 HTTP & async, 05 Testing | 12 | |
| 4 | 06 Data & SQL | 6 + review | [02 · The engagement lifecycle](fde/02-the-engagement-lifecycle.md) |
| 5 | **07 Claude API basics**, 08 Prompting | 13 | [04 · Discovery & scoping](fde/04-discovery-and-scoping.md) |
| 6 | **09 Tools & agents** | 8 + review | |
| 7 | 10 RAG | 8 + review | [05 · Stakeholders & communication](fde/05-stakeholders-and-communication.md) |
| 8 | 11 Evals | 6 + review | |
| 9 | 12 Production LLM | 8 | [06 · Security & privacy](fde/06-security-privacy-compliance.md) |
| 10 | 13 MCP, 14 Serving & deploy (part 1) | 8 | [07 · Customer environments](fde/07-deploying-in-customer-environments.md) |
| 11 | 14 (part 2), **Engagement 01** | 14 | [08 · Handoff](fde/08-handoff-and-enablement.md) |
| 12 | Engagements 02 + 03, roleplay, retake the skills map | 16 | [09](fde/09-feedback-to-product.md), [10 · Career](fde/10-career-and-interviews.md) |

## Track B — fast track (already fluent in Python)

Skim 01–06 (do only the exercises that feel unfamiliar), then **~5 weeks at ~15 h/week**:

1. **07 → 08 → 09** (the heart of the course), with `fde/01` and `fde/04`
2. **10 → 11**, with `fde/05`
3. **12 → 13 → 14**, with `fde/06`–`07`
4. **Engagement 01** (full lifecycle), then 02 and 03
5. `fde/08`–`10`, roleplay twice, and build one portfolio write-up

## Milestones — you are ready when…

| After | You can… |
|---|---|
| Module 07 | explain one API call on a whiteboard and debug "it cut off" / "it forgot" |
| Module 09 | build a tool-using agent with a step limit and an approval gate |
| Module 11 | show a customer an eval table instead of saying "it seems good" |
| Module 14 | ship a streaming, authenticated service with a health check and a runbook |
| Engagement 01 | narrate a whole customer project: discovery, scope, build, eval, deploy, handoff |

## Keep it honest

- **Time-box exercises**: 45 minutes stuck → read the hint, then the solution, then redo it from memory tomorrow.
- **Teach it back**: after each module, explain it aloud as if to a customer. If you stumble, reread that section.
- **Commit as you go** (see [`docs/github-publishing.md`](docs/github-publishing.md)); a green commit history is a portfolio.
