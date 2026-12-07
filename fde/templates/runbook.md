# Template · Runbook

> **When to use:** before go-live. Test it by handing it to someone who did not build the system and watching them use it.
> **Who reads it:** the on-call engineer at 2 a.m., half awake. Write for that person: short steps, exact commands, no history lessons.
> **Rule:** every alert links to a section here. An alert with no runbook entry is a page that makes someone angry. See [07 · Deploying in customer environments](../07-deploying-in-customer-environments.md).

```mermaid
flowchart LR
    D["Discovery"] --> S["Scoping"]
    S --> B["Build"]
    B --> E["Eval"]
    E --> P["Deploy"]
    P --> H["Handoff"]
    H --> X["Expand"]
    classDef here fill:#fde68a,stroke:#b45309,color:#111
    class P,H here
```

Copy everything below the line.

---

# Runbook: `<service name>` · owner `<team>` · last tested `<date>`

## 1. What it does (3 lines)

`<Reads new tickets from the queue, asks the model to classify each one, writes the suggested queue back to the ticketing system.>`
Business impact if down: `<agents route by hand; first response time grows ~2x>`

## 2. Where to look

| What | Link or command |
|---|---|
| Dashboard | `<url>` |
| Logs (search by `request_id`) | `<url or command>` |
| Config and prompt version | `<repo path / config key>` |
| Last deploy | `<command>` |

## 3. People

| Role | Who | How to reach |
|---|---|---|
| On-call (primary) | `<name or rota>` | `<pager / channel>` |
| Escalation | `<team lead>` | `<...>` |
| Vendor / model provider status | `<status page url>` | `<support route>` |

## 4. Alerts and first moves

| Alert | Probably means | First checks (in order) | Fix |
|---|---|---|---|
| Error rate above 5% for 10 min | provider or network trouble | 1. status page 2. proxy and DNS 3. sample 3 errors by `request_id` | wait, or fail over to the manual queue |
| `stop_reason=max_tokens` rising | prompts or outputs grew | 1. recent prompt change 2. input length p95 | raise limit or shorten input; roll back prompt |
| Accuracy on canary set below `<80%>` | prompt, model or data drift | 1. last prompt/model change 2. new ticket types | roll back to last good version |
| Spend above `<$>` per day | loop or traffic spike | 1. calls per hour 2. retries | pause the worker; find the caller |

## 5. Rollback (copy-paste ready)

1. `<command to pin the previous prompt version>`
2. `<command to restart workers>`
3. Verify: `<command that runs 10 canary tickets and prints PASS/FAIL>`
4. Post in `<channel>`: "Rolled back to `<version>` at `<time>`. Investigating."

## 6. Routine tasks

- Rotate API key: `<steps; who approves>`
- Change prompt or model: run the eval first, then `<deploy steps>`, then watch the dashboard for 30 minutes.
- Pause everything (kill switch): `<command or config flag>`

## 7. Known issues

| Symptom | Cause | Workaround |
|---|---|---|
| Duplicate suggestions after a restart | at-least-once queue delivery | safe to ignore; dedupe key is the ticket id |

---

### Worked example note (Globex Logistics)

Their on-call engineer had never seen the system. In the handoff test they followed section 4 for a staged "rate limit" alert and fixed it in 11 minutes. The missing line they found: where the kill switch lives. It went into section 6.

Back to [the engagement lifecycle](../02-the-engagement-lifecycle.md)
