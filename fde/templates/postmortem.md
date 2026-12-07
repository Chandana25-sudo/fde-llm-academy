# Template · Postmortem (blameless)

> **When to use:** after any incident that hurt users, cost real money, or came close: a bad deploy, a wrong batch of outputs, a missed deadline. Write it within 3 working days, while people remember.
> **Who reads it:** your team, the customer owner, and (sanitised) the product team. It is how you earn the right to be trusted with the next incident.
> **Rule:** blameless means we ask "how did our system let this happen?", never "who did it?". People who fear blame hide facts, and you lose the facts.

```mermaid
flowchart LR
    D["Discovery"] --> S["Scoping"]
    S --> B["Build"]
    B --> E["Eval"]
    E --> P["Deploy"]
    P --> H["Handoff"]
    H --> X["Expand"]
    classDef here fill:#fde68a,stroke:#b45309,color:#111
    class P,H,X here
```

Copy everything below the line.

---

# Postmortem: `<short title>` · incident date `<date>` · author `<you>` · status draft / reviewed

## 1. Summary (3 sentences)

`<What happened, who was affected, how it was fixed.>`

## 2. Impact

| Who | What they experienced | How long | How many |
|---|---|---|---|
| `<Globex AP clerks>` | `<Duplicate invoices posted to the ledger>` | `<6 hours>` | `<212 invoices>` |

Money or risk exposure: `<$ amount, or "none">` · Data exposed: `<none / describe>`

## 3. Timeline (times in one timezone)

| Time | What happened | Source |
|---|---|---|
| 09:02 | Deploy of prompt v14 | deploy log |
| 09:40 | First alert: duplicate-rate above threshold | dashboard |
| 10:15 | Customer reports duplicates in the ledger | chat |
| 10:30 | We pause the worker (kill switch) | runbook section 6 |
| 15:05 | Fix verified on canary; resumed | eval run |

## 4. Root cause (ask "why" until it is about the system)

1. Why were invoices posted twice? `<A retry re-sent a message that had already succeeded.>`
2. Why did a retry re-send? `<The write was not idempotent; no dedupe key.>`
3. Why no dedupe key? `<Not in the design review checklist; the eval set had no retry cases.>`
4. Why did it reach production? `<No test simulated a timeout after a successful write.>`

**Root cause:** `<Non-idempotent writes combined with at-least-once retries.>`
**Contributing factors:** `<Alert threshold was too loose; runbook did not mention the kill switch.>`

## 5. What went well / what went badly / where we got lucky

- Well: `<Kill switch worked in 15 minutes.>`
- Badly: `<The customer found it before our alert did.>`
- Lucky: `<It happened on a day with low volume.>`

## 6. Action items

| Action | Type | Owner | Due | Done |
|---|---|---|---|---|
| Add dedupe key on ledger write | prevent | `<me>` | `<date>` | [ ] |
| Alert on duplicate rate above 0.5% | detect | `<me>` | `<date>` | [ ] |
| Add "timeout after success" case to the eval set | prevent | `<me>` | `<date>` | [ ] |
| Put the kill switch at the top of the runbook | mitigate | `<customer on-call>` | `<date>` | [ ] |

Types: **prevent** (cannot happen), **detect** (we notice sooner), **mitigate** (less damage). Aim for at least one of each. Every action has one owner and one date.

## 7. Feedback for the product team

`<Idempotency guidance for tool calls is missing from the docs; filed as <link>. See 09 · Feedback to product.>`

---

Back to [the engagement lifecycle](../02-the-engagement-lifecycle.md)
