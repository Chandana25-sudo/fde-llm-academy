# Template · Eval plan

> **When to use:** write the first draft during scoping (it *is* your success criteria made testable), refine before you build much, re-read before every release.
> **Who reads it:** sponsor (the ship bar), domain experts (they label), engineers (they run it), security (what data is in the set).
> **Rule:** agree the bar **before** you see the numbers. Otherwise the bar moves to wherever the result landed. Background: [module 11 · Evals](../../modules/11_evals/README.md).

```mermaid
flowchart LR
    D["Discovery"] --> S["Scoping"]
    S --> B["Build"]
    B --> E["Eval"]
    E --> P["Deploy"]
    P --> H["Handoff"]
    H --> X["Expand"]
    classDef here fill:#fde68a,stroke:#b45309,color:#111
    class E here
```

Copy everything below the line.

---

# Eval plan: `<project>` · v`<1>` · owner `<you>` · reviewed with `<domain expert>`

## 1. Question this eval answers

`<Is the triage suggestion good enough that an agent can accept it without re-reading the whole ticket?>`

## 2. Dataset

| Item | Decision |
|---|---|
| Source | `<real tickets, last 3 months, redacted>` |
| Size | `<200 to start; 500 by pilot>` |
| Split | `<dev set to tune on (100) / test set locked until release (100)>` |
| Labels by | `<two Tier 2 agents; disagreements resolved by lead>` |
| Coverage | `<all 9 queues; at least 15 per queue; 20 deliberately hard cases>` |
| Sensitive data | `<redacted by script X; reviewed by customer security>` |
| Refresh | `<add 20 real failures every month>` |

## 3. Metrics, graders and the bar

| Metric | Grader | Ship bar | Floor (never below) |
|---|---|---|---|
| Queue accuracy | code (exact match) | `<>= 85%>` | `<80%>` |
| Reply draft acceptable | LLM judge with rubric, spot-checked by a human on 30 | `<>= 80%>` | `<70%>` |
| Leaks a card number | code (pattern scan) | `<0>` | `<0>` |
| p95 latency | timer | `<< 5 s>` | `<8 s>` |
| Cost per ticket | usage logs | `<< $0.01>` | `<$0.02>` |

LLM-judge rule: the judge prompt is versioned, and a human grades 30 outputs per release to check the judge still agrees.

## 4. How we run it

- Command: `<uv run python eval/run.py --set test>` · runtime `<~4 min>` · cost `<~$1>`
- Runs on: every prompt/model change, and nightly on the canary set
- Output: one table per run, stored with the git commit and prompt version

## 5. Release rule

Ship only if every metric meets the **bar** on the locked test set, and no metric is worse than the previous release by more than `<2 points>`. A miss on a **floor** metric blocks release with no exceptions.

## 6. Known gaps (be honest)

- `<No Spanish tickets in the set yet>`
- `<Judge is weaker on sarcasm; humans check those>`

---

### Worked example note (Acme Support)

The first draft only had "accuracy". The customer's support lead added the card-number line: "I can forgive a wrong queue. I cannot forgive leaking a card number into a draft." It became a zero-tolerance floor and shaped the redaction design. Ask your domain expert: "What is the worst thing it could do?"

Back to [the engagement lifecycle](../02-the-engagement-lifecycle.md)
