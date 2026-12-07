# Template · Weekly status update

> **When to use:** every week from kickoff to handoff, at the same time, even when nothing happened ("no change" is information).
> **Who reads it:** the sponsor (30 seconds, on a phone), the project lead (the details), and anyone forwarded to. Write the top for the first reader.
> **Rule:** status first, then evidence. No surprises: bad news goes in the *first line* and was already mentioned to the sponsor by chat or call. See [05 · Stakeholders and communication](../05-stakeholders-and-communication.md).

```mermaid
flowchart LR
    D["Discovery"] --> S["Scoping"]
    S --> B["Build"]
    B --> E["Eval"]
    E --> P["Deploy"]
    P --> H["Handoff"]
    H --> X["Expand"]
    classDef here fill:#fde68a,stroke:#b45309,color:#111
    class B,E,P here
```

Copy everything below the line into an email or a chat post. Aim for under 200 words.

---

**Subject: `<Project>` status, week `<n>`: `<GREEN / AMBER / RED>` · `<one-line reason>`**

**Status:** `<GREEN>` on track · `<AMBER>` at risk, plan below · `<RED>` off track, decision needed

**TL;DR:** `<One sentence a busy sponsor can act on.>`

**Metric** (vs target in the [scope](one-page-scope.md)):

| Metric | Last week | This week | Target |
|---|---|---|---|
| `<Routing accuracy (eval set)>` | `<71%>` | `<78%>` | `<85%>` |

**Done this week**

- `<Shipped label-confusion fix; accuracy +7 points>`
- `<Security questionnaire sent>`

**Next week**

- `<Add Spanish tickets to the eval set>`
- `<Pilot setup with 10 agents>`

**Risks and blockers** (owner, date)

| Item | Owner | Needed by |
|---|---|---|
| `<Sandbox access still pending>` | `<customer IT lead>` | `<Wed>` |

**Decisions needed from you:** `<none>` or `<Option A or B by Friday; I recommend A because ...>`

---

### Worked example (Acme Support)

**Subject: Triage copilot status, week 5: AMBER · accuracy 78%, target 85%, access delay**

**TL;DR:** On track to hit the target by week 8 *if* sandbox access lands by Wednesday; otherwise the pilot slips a week.

Accuracy rose from 71% to 78% after we merged two overlapping categories (agreed with Tier 2). The remaining errors are mostly refund-versus-billing tickets; I am adding 60 labelled examples.

**Blocker:** sandbox access (requested week 2). **Owner:** Acme IT lead. **Needed by:** Wednesday.

**Decision needed:** none this week.

### Habits that make this work

- Same day, same channel, every week. Predictability is the product.
- Name the owner and the date for every blocker.
- Never use a colour you would not defend on a call. AMBER is the honest colour more often than people admit.

Back to [the engagement lifecycle](../02-the-engagement-lifecycle.md)
