# Template · One-page scope

> **When to use:** the end of discovery, before you build anything. See [04 · Discovery and scoping](../04-discovery-and-scoping.md).
> **Who reads it:** the sponsor (signs it), the end-user lead (checks it), and you (it is your defence when the scope creeps).
> **Rule:** one page. If it does not fit, you have two projects.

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

# `<Project name>` · scope v`<1>` · `<date>`

**Customer:** `<name>` · **Sponsor:** `<name, role>` · **Our owner:** `<you>` · **Status:** draft / agreed

## Problem (two sentences)

`<Who> currently <does what, how slowly or badly>. This costs <number: hours, money, customers>.`

## What we will build

`<One paragraph. A noun and a verb: "A service that classifies each incoming ticket and drafts a first reply, shown to the agent for approval.">`

## Success criteria (measurable, with a baseline)

| Metric | Baseline today | Target | How measured | By when |
|---|---|---|---|---|
| `<Routing accuracy on the 200-ticket test set>` | `<58% (agents, sampled)>` | `<>= 85%>` | `<eval set labelled by Tier 2>` | `<week 6>` |
| `<Median first response>` | `<9 h>` | `<< 2 h>` | `<ticketing system report>` | `<week 10>` |

## In scope

- `<English-language tickets from the email and web-form channels>`
- `<Routing to the 9 existing queues>`

## Non-goals (we will NOT do this)

- `<Auto-sending replies without an agent>`
- `<Voice, chat, or social channels>`
- `<Changing the queue structure>`

## Assumptions and customer dependencies

| We assume | Owner | Needed by |
|---|---|---|
| `<500 redacted sample tickets delivered>` | `<customer name>` | `<week 1>` |
| `<Sandbox access to the ticketing system>` | `<customer name>` | `<week 2>` |

## Top three risks

1. `<Free-text fields contain card numbers (see risk register R2)>`
2. `<Labels are inconsistent between agents>`
3. `<Security review is slower than the build>`

## Milestones

`<week 2: baseline + eval set · week 5: working slice in sandbox · week 8: pilot with 10 agents · week 10: go / no-go>`

## Change rule

New asks go on a list. We review the list every `<Friday>`. Anything that moves a date or a metric needs a new version of this page.

## Sign-off

| Name | Role | Date |
|---|---|---|
| `<sponsor>` | Sponsor | |
| `<you>` | FDE | |

---

### Worked example note (Acme Support)

The sentence that saved this scope later: "Auto-sending replies without an agent" was in **non-goals**. Week 7, a VP asked for it. The answer was: "That is a great v2, and it needs its own eval and approval. Want me to add it to the list for the Friday review?"

Back to [the engagement lifecycle](../02-the-engagement-lifecycle.md)
