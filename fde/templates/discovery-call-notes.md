# Template · Discovery call notes

> **When to use:** during and right after every discovery call (see [04 · Discovery and scoping](../04-discovery-and-scoping.md)).
> **Who reads it:** you first. Then your teammate who joins next week, and the sponsor if you send it back as a recap.
> **Rule:** write the notes within an hour of the call. Memory of *who said what* fades fast.

```mermaid
flowchart LR
    D["Discovery"] --> S["Scoping"]
    S --> B["Build"]
    B --> E["Eval"]
    E --> P["Deploy"]
    P --> H["Handoff"]
    H --> X["Expand"]
    classDef here fill:#fde68a,stroke:#b45309,color:#111
    class D here
```

Copy everything below the line into your notes file.

---

## Call: `<customer> · <topic>` · `<YYYY-MM-DD>` · `<30/45/60>` min

| Who | Role | Owns | Stance (champion / neutral / skeptic) |
|---|---|---|---|
| `<name>` | `<title>` | `<budget / workflow / security / data>` | `<...>` |

## 1. Outcome (their words, then a number)

- In their words: "`<verbatim quote>`"
- As a metric: `<metric>` goes from `<baseline>` to `<target>` by `<date>`
- Who feels it if we fail: `<role>`

## 2. Workflow, as it is today

| Step | Who does it | Tool they use | Time / volume | Pain |
|---|---|---|---|---|
| 1 | `<role>` | `<tool>` | `<n per day>` | `<...>` |

Workaround mentioned in passing (often the real problem): `<...>`

## 3. Data

- Where it lives: `<system>` · format: `<CSV / PDF / API / database>`
- Volume: `<n per day>` · history available: `<months>`
- Sensitive content (PII, contracts, health, payment): `<yes / no / unknown>`
- Labelled examples exist? `<yes: n / no>` · who can give us 50 real samples: `<name>`

## 4. Users, systems, constraints

- Users and how many: `<...>` · what they do if the AI is wrong: `<...>`
- Systems we must plug into: `<ticketing system / ERP / SSO>`
- Constraints (security review, network, data residency, deadlines, headcount): `<...>`
- Risk that keeps the sponsor awake: `<...>`

## 5. Is this an LLM problem? (gut check)

`<yes / maybe / no>` because `<rules would do it / language is messy / needs judgment / volume is tiny>`

## 6. Say-back (read this aloud before you hang up)

"So the goal is `<metric>`, for `<users>`, using `<data>`, and the things we are *not* doing are `<non-goals>`. Did I get that right?"

## 7. Follow-ups

| Action | Owner | Due |
|---|---|---|
| Send recap and draft one-pager | me | `<+1 day>` |
| Share 50 sample tickets (redacted) | `<customer name>` | `<date>` |

---

### Worked example (Acme Support, ticket triage)

- Outcome: "Our first response time is 9 hours and customers are leaving." Metric: median first response from 9h to under 2h by end of quarter.
- Workflow step 2: agents read each ticket and copy a category into the ticketing system by hand. About 1,800 tickets per day, 40 seconds each.
- Workaround in passing: "Tier 2 re-routes about a quarter of tickets anyway." That is the real problem: the categories are wrong, not slow.
- Data: 14 months of tickets, but only the last 3 months are labelled. Free-text fields contain card numbers sometimes (sensitive: yes).
- Say-back: "We will route tickets to the right queue and draft a first reply. We will *not* send replies without an agent reading them."

Back to [the engagement lifecycle](../02-the-engagement-lifecycle.md)
