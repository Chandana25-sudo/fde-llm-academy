# Template · Demo script

> **When to use:** before any demo longer than "let me show you something quick". Rehearse it out loud once.
> **Who reads it:** you (and a colleague who plays the skeptic). The audience never sees it.
> **Rule:** a demo that builds trust *shows a failure on purpose* and shows how the system handles it. Live demos with LLMs surprise you; script the path and keep a recorded backup. See [05 · Stakeholders and communication](../05-stakeholders-and-communication.md).

```mermaid
flowchart LR
    D["Discovery"] --> S["Scoping"]
    S --> B["Build"]
    B --> E["Eval"]
    E --> P["Deploy"]
    P --> H["Handoff"]
    H --> X["Expand"]
    classDef here fill:#fde68a,stroke:#b45309,color:#111
    class B,E,H here
```

Copy everything below the line.

---

# Demo: `<what>` · for `<audience>` · `<date>` · `<20>` min

## 1. Goal and audience

- Who is in the room: `<sponsor, 2 agents, IT lead>`
- What they should believe afterwards: `<"It saves my agents time, and I know where it can be wrong.">`
- The one decision or next step I want: `<approve a 10-agent pilot>`

## 2. Run of show

| Min | I do | They should notice | Say this |
|---|---|---|---|
| 0-2 | State the problem with *their* number | We listened | "Today a ticket waits 9 hours for a first reply. The target is 2." |
| 2-6 | Golden path: one real ticket, end to end | It is fast and the answer shows its source | "Here is the ticket, the suggested queue, and the sentence it based that on." |
| 6-10 | Two more tickets from their own data | It is not a cherry-picked example | "These are from last Tuesday. I did not choose them." |
| 10-13 | **Planned failure**: an ambiguous ticket | It can be wrong, and it says so | "This one it gets wrong, and here is what the agent sees. This is why an agent approves every reply." |
| 13-16 | Metrics: eval table and cost per ticket | Numbers, not adjectives | "On 200 labelled tickets: 78% today, target 85%." |
| 16-20 | Next steps and questions | Clear ask | "I would like 10 agents for 2 weeks. Here is what we measure." |

## 3. Data and inputs (prepared, tested)

| Item | Where | Why this one |
|---|---|---|
| Golden-path ticket | `<file/id>` | `<clear case; always works>` |
| Hard ticket | `<file/id>` | `<ambiguous refund vs billing; shows the failure mode>` |
| Backup recording | `<link>` | `<if the network or API fails>` |

## 4. Pre-flight (30 minutes before)

- [ ] Network works from the room; VPN and proxy tested
- [ ] Credentials valid; spend limit not hit
- [ ] Demo data contains no real customer PII on screen
- [ ] Notifications off; screen resolution large enough to read from the back
- [ ] Ran the whole script once in the last hour

## 5. If it goes wrong

| Problem | What I do |
|---|---|
| The model gives a strange answer | "That's a good example of why we have approval. Let me show what the agent would see." Then move on. |
| A request times out | Retry once. If it fails again, switch to the recording and say so plainly. |
| A tough question I cannot answer | "I don't know yet. I'll find out and send it by tomorrow noon." Write it down in front of them. |

## 6. After

- [ ] Send a recap with the demo recording and the answers owed, within 24 hours
- [ ] Log questions asked; they are your next FAQ and sometimes your next feature

---

### Worked example note (Initech Insurance)

The planned failure was a claim note that mentioned two policies. The system picked the wrong one, and the demo showed the "show source" panel catching it. The compliance officer's comment afterwards: "That is the first time a vendor showed me it failing." The pilot was approved that week.

Back to [the engagement lifecycle](../02-the-engagement-lifecycle.md)
