# Template · Risk register

> **When to use:** start it in scoping, review it every week with the sponsor until handoff. It is a living table, not a document.
> **Who reads it:** sponsor and project lead (weekly), security contact (the rows tagged Security), your manager.
> **Rule:** every row has an owner and a *trigger* (the thing that tells you it is happening). A risk with no owner is just worry.

```mermaid
flowchart LR
    D["Discovery"] --> S["Scoping"]
    S --> B["Build"]
    B --> E["Eval"]
    E --> P["Deploy"]
    P --> H["Handoff"]
    H --> X["Expand"]
    classDef here fill:#fde68a,stroke:#b45309,color:#111
    class S here
```

Copy everything below the line.

---

## How to score

Likelihood and impact each 1 to 3 (1 low, 3 high). **Score = L x I.** Anything 6 or more is discussed out loud every week. Anything 9 gets a named escalation path.

## Register: `<project>` · last reviewed `<date>`

| ID | Risk | Category | L | I | Score | Owner | Mitigation | Trigger (how we will know) | Status |
|---|---|---|---|---|---|---|---|---|---|
| R1 | `<Labels disagree between agents, so the eval is noisy>` | Data | 2 | 3 | 6 | `<me>` | `<Two reviewers label 100 items; measure agreement>` | `<Agreement below 80%>` | open |
| R2 | `<Free text contains card numbers>` | Security | 3 | 3 | 9 | `<customer security lead>` | `<Redact before the model call; test with seeded fake numbers>` | `<Any card number found in logs>` | mitigating |
| R3 | `<Security review takes longer than the build>` | Schedule | 2 | 2 | 4 | `<me>` | `<Send the data-flow diagram in week 1; book the review slot now>` | `<No reviewer assigned by week 3>` | open |
| R4 | `<Sponsor changes role mid-project>` | People | 1 | 3 | 3 | `<me>` | `<Second sponsor in the weekly status email>` | `<Sponsor misses 2 syncs>` | watching |
| R5 | `<Model output is wrong in a way users trust>` | Quality | 2 | 3 | 6 | `<me>` | `<Show source text next to every suggestion; agent approves>` | `<Override rate below 5% (too trusting)>` | mitigating |
| R6 | `<Rate limits during month-end spike>` | Reliability | 2 | 2 | 4 | `<customer platform lead>` | `<Queue and slow down; load test at 3x>` | `<429 rate above 1%>` | open |

Categories to prompt your thinking: Data, Security, Quality, Schedule, People, Reliability, Cost, Adoption.

## Closed risks

| ID | How it ended | Date |
|---|---|---|
| `<R0>` | `<Sample data delivered in week 1>` | `<date>` |

## Weekly review checklist

- [ ] Any score changed? Say why in one line.
- [ ] Any trigger fired? Escalate the same day.
- [ ] Any new risk from this week's surprises?
- [ ] Anything to close?

---

### Worked example note (Initech Insurance)

R2 started as "PII might be in the data" and scored 4. A single question to the claims lead ("do adjusters paste policy numbers into notes?") turned it into "yes, daily" and 9. That one question changed the architecture: redaction moved to the front of the pipeline.

Back to [the engagement lifecycle](../02-the-engagement-lifecycle.md)
