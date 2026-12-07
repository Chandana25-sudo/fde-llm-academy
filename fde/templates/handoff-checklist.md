# Template · Handoff checklist

> **When to use:** start it at kickoff (yes, really), review it weekly in the last third of the project, and hold a handoff meeting when most boxes are ticked.
> **Who reads it:** the customer's owner (they sign), their on-call team, your manager.
> **Rule:** "handed off" means *their* people did each step *without you typing*. See [08 · Handoff and enablement](../08-handoff-and-enablement.md).

```mermaid
flowchart LR
    D["Discovery"] --> S["Scoping"]
    S --> B["Build"]
    B --> E["Eval"]
    E --> P["Deploy"]
    P --> H["Handoff"]
    H --> X["Expand"]
    classDef here fill:#fde68a,stroke:#b45309,color:#111
    class H here
```

Copy everything below the line.

---

# Handoff: `<project>` · customer owner `<name>` · target date `<date>`

## 1. Code and access

- [ ] Repository transferred or shared; customer admin holds owner rights
- [ ] All infrastructure is described as code or documented step by step
- [ ] Secrets live in the customer's secrets store; my personal keys are revoked
- [ ] Customer has rotated the model-provider key once, successfully
- [ ] Architecture diagram and data-flow diagram are in the repo

## 2. Operations

- [ ] [Runbook](runbook.md) written **and** used by someone who did not write it
- [ ] Dashboard and alerts exist; alerts go to a rota that is not me
- [ ] Rollback was rehearsed by the customer (date: `<...>`)
- [ ] Cost and rate-limit ceilings agreed and configured
- [ ] Named on-call owner: `<name>`

## 3. Quality

- [ ] [Eval plan](eval-plan.md) and the eval set are in the repo, with one command to run them
- [ ] Customer ran the eval themselves and got the same numbers (+/- noise)
- [ ] Prompt and model change procedure documented (eval first, then deploy)
- [ ] Known limitations written down in plain language

## 4. People

| Session | Audience | Date | Recorded |
|---|---|---|---|
| How to use it | end users | `<date>` | `<link>` |
| How to read the dashboard | ops and support leads | `<date>` | `<link>` |
| How to debug and change it | engineers on call | `<date>` | `<link>` |

- [ ] A one-page user guide exists (with the 3 things it is bad at)
- [ ] Customer champion can answer the top 10 questions without me

## 5. Business

- [ ] Success metrics reviewed with the sponsor against the baseline (numbers: `<...>`)
- [ ] Open risks transferred to the customer's register with owners
- [ ] Support path after handoff agreed: `<who to ask, response time, how long>`

## 6. Expansion

- [ ] Backlog of next ideas ranked by value and effort
- [ ] Feedback to our product team sent (see [09](../09-feedback-to-product.md))

## Sign-off

| Name | Role | Date |
|---|---|---|
| `<customer owner>` | Owner | |
| `<you>` | FDE | |

---

### Worked example note (Acme Support)

Box 3.2 ("Customer ran the eval themselves") failed the first time: their laptop had a different Python version and the script broke. Fixing that took an afternoon, and it is why the box exists. Better found in the rehearsal than at 2 a.m. in month three.

Back to [the engagement lifecycle](../02-the-engagement-lifecycle.md)
