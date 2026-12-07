# 06 · Security, privacy and compliance

> **Time:** ~50 min · **Pairs with:** [module 12 · Production LLM engineering](../modules/12_production_llm/README.md) (safety, prompt injection), [module 09 · Tool use and agents](../modules/09_tool_use_and_agents/README.md) (guardrails), the [risk-register template](templates/risk-register.md), [07 · Deploying in customer environments](07-deploying-in-customer-environments.md)
>
> 🎬 One animated diagram loops below. 🧭 This doc is about *questions to expect and who to ask*, not answers to memorise.

## 🎯 After this you can

- predict the security and privacy questions a customer will ask, before they ask them
- draw a data-flow diagram with trust boundaries, and fill in a data inventory
- explain prompt injection and data exfiltration with a concrete example, and name the defences
- apply least privilege to credentials, data access and tools
- prepare for a security review: what to bring, who to ask, what never to guess
- say "I don't have the current written answer; I'll get it from our security team" and keep your credibility

> [!WARNING]
> **No legal claims here.** This guide does not tell you what any law, certification or contract requires or provides. Your company's security, privacy and legal teams own those answers, and they change. Never quote retention periods, residency options, certifications or contract terms from memory. Link to the current official document, or say you will find out.

> [!NOTE]
> **Why it matters:** week 2, the pilot is nearly ready. The compliance officer at Initech Insurance sends a 140-row spreadsheet and one question marked urgent: "Where does the claim note text go after the user clicks Send?" If your answer is "to the API", the review stops for three weeks. If your answer is a one-page data-flow diagram and a table saying what is sent, what is stored, where, and for how long, with owners named, the review takes two days.

---

## 1. What customers ask, and who answers

Almost every enterprise question is a version of one worry: *"What happens to our data, and who is accountable if it goes wrong?"* Your job is to route each question to the person who can answer it accurately, fast.

| They ask | What they are really worried about | Who answers (on your side) | What you bring |
|---|---|---|---|
| "Do you keep our data? For how long?" | data sitting somewhere unknown | security / privacy team, plus your own design | your data inventory; the provider's *current* written terms |
| "Is our data used to train models?" | competitors or the public learning from it | your company's legal and product teams | the current written statement; never from memory |
| "Where is the data processed? Which region?" | residency expectations in their contracts | cloud/platform team and legal | architecture diagram with regions; the options that exist |
| "Do you have SOC 2 or ISO reports?" | proof of independent controls | security / compliance team | what can be shared, under what terms, and by whom |
| "Will you sign our DPA?" | contractual accountability for personal data | legal / contracts team | nothing: you route it, you do not negotiate it |
| "Who are your subprocessors?" | third parties touching their data | legal / security | your company's current official list |
| "How is data encrypted and who can access it?" | insider and breach risk | security team plus your design | access model; key management story |
| "Is PII sent to the model?" | exposure of personal data | **you**, with the customer's privacy lead | data flow and redaction design (section 2) |
| "Can someone trick it into leaking data?" | AI-specific attacks | **you**, with security | threat model and injection tests (section 4) |
| "What happens if there is an incident?" | notification and response | security and your account team | incident process; the [runbook](templates/runbook.md) |
| "Can you pass our penetration test or questionnaire?" | unknown unknowns | security team | early start; owners for each question |

```mermaid
flowchart TD
    Q["A question arrives"] --> T{"What kind?"}
    T -->|"Design of THIS system"| M["You answer<br/>with the data-flow diagram"]
    T -->|"Company policy or certification"| S["Security / compliance team"]
    T -->|"Contract, DPA, liability"| L["Legal / contracts team"]
    T -->|"Product behaviour or roadmap"| P["Product team"]
    T -->|"Not sure"| A["Ask your manager,<br/>do not guess"]
    M --> R["Write the answer down<br/>with an owner and a date"]
    S --> R
    L --> R
    P --> R
    A --> R
```

Here is how you say it when it is not yours to answer:

> "That is a policy question, and I want to give you the current, written answer, not my memory of it. I'll ask our security team today and send it to you by Thursday noon."

Then do it. A fast, correct "I'll find out" beats a quick wrong answer, every time.

## 2. Draw the data flow first

If you do one thing from this doc, do this: **draw where the data goes**, before anyone asks. Show the trust boundaries (the lines where data leaves one party's control) and label every arrow with *what* crosses it.

```mermaid
flowchart LR
    subgraph CUST["Customer environment"]
        U["Users"] --> APP["Your app"]
        APP --> RED["Redaction step"]
        APP --> DB[("Ticket store")]
        VAULT[("Secrets store")] --> APP
        LOG[("Logs and traces")]
        APP --> LOG
    end
    subgraph GW["Customer LLM gateway"]
        G["Auth, limits,<br/>audit log"]
    end
    subgraph PROV["Model provider"]
        M["Claude API"]
    end
    RED -->|"redacted text"| G
    G -->|"redacted text"| M
    M -->|"suggestion"| G
    G -->|"suggestion"| APP
```

For **each arrow**, be ready to answer: *What data? Why is it needed? Is it encrypted in transit? Is it logged? Where is it stored, for how long, and who can read it?*

Then keep a **data inventory**, one row per kind of data:

| Data | Sensitivity | Sent to the model? | Stored where | Retention | Owner |
|---|---|---|---|---|---|
| Ticket text | contains PII sometimes | yes, after redaction | customer ticket store | `<customer policy>` | Acme support lead |
| Card numbers in free text | high | **never** (redacted first) | not stored by us | n/a | Acme security |
| Model outputs (suggestions) | low to medium | n/a | customer database | `<agreed>` | Acme support lead |
| Request logs | medium | n/a | customer log store | `<agreed>` | Acme platform lead |
| Eval set | medium (real tickets, redacted) | yes (for judging) | repo, access-controlled | `<agreed>` | us, then customer |

> [!TIP]
> In module 12 you will log every call with a request id and token counts. Log *metadata* by default, not full prompts. If you must log content to debug, treat that log store as sensitive data with its own owner and retention.

## 3. Preparing for a security review

Security reviews are slow when they start late and fast when you arrive prepared. Treat the review as a *project phase* with a date, not an obstacle you hit in week 8.

**Start in scoping.** Add "security review" to the [risk register](templates/risk-register.md) in week 1, name the reviewer, and book their time.

**Bring a pack**:

- [ ] one-page description of what the system does and does not do
- [ ] the data-flow diagram with trust boundaries (section 2)
- [ ] the data inventory table
- [ ] the access model: who and what can read, write, delete, and how that is enforced (SSO, roles, scopes)
- [ ] where secrets live and how they rotate
- [ ] logging and monitoring: what is recorded, who sees it, how long it is kept
- [ ] the injection and leakage tests you ran (section 4) and their results
- [ ] a pointer to your company's current security documentation, supplied by your security team
- [ ] a list of open questions, each with an owner and a date

**Ground rules for answering a questionnaire**

| Do | Do not |
|---|---|
| Answer from the design and the evidence | Answer from memory about company policy |
| Say "not applicable" and explain why | Leave blanks |
| Send unknowns to a named owner with a date | Say "should be fine" |
| Keep a reusable answers document | Re-invent the answer every time |
| Flag anything you would not be comfortable with | Hide weak spots; reviewers find them |

> [!IMPORTANT]
> Never promise a certification, a retention period or a residency option you have not confirmed in writing with the owning team. An accidental promise in a chat thread is still a promise in the customer's eyes.

## 4. Prompt injection and data exfiltration

LLMs do not separate "instructions" from "data" the way a database separates SQL from parameters. Everything in the prompt is text, and the model may follow instructions that appear inside content you only meant it to *read*. That is **prompt injection**. When it makes the system *send data somewhere it should not go*, that is **exfiltration**.

![Prompt injection and data exfiltration](assets/fde-prompt-injection.svg)

1. An attacker hides instructions in content your app will read later: a PDF, an email, a web page.
2. Your app fetches that content as ordinary context for a perfectly legitimate request.
3. The hidden text lands in the prompt, right next to your real instructions.
4. Claude may follow it and ask for a tool call: "email this file to the attacker".
5. Your code is the checkpoint: recipient allowlist, least-privilege scopes, human approval for sends.
6. Legitimate calls pass. The injected one is refused and logged for the security team.

**Where injection arrives from:** uploaded documents, retrieved web pages, emails, support tickets, a customer's free-text fields, tool results, even file names. Anything a stranger can write that your system will later read.

**The risky combination.** Be alarmed when one system has all three:

1. **access to private data** (tickets, contracts, customer records)
2. **exposure to untrusted content** (email, web, uploads)
3. **a way to communicate outwards** (send email, call a URL, render an image link, write to a shared page)

If you have all three, an attacker only needs to plant text. Remove one leg of the triangle and most attacks lose their payoff.

**Defences that work (layered, mostly in your code, not in the prompt)**

| Defence | In practice |
|---|---|
| Treat all outside text as untrusted | Label it as data in the prompt; never let it change your system instructions |
| Least-privilege tools | `get_ticket(id)`, not `run_sql(query)`; read-only unless writing is the product |
| Enforce policy in code | Allowlists for recipients and domains; validate arguments against a schema; the model's output is a *request*, not a command |
| Human approval for side effects | Sending, paying, deleting and external posts need a person (module 09) |
| Separate read from write | A component that reads untrusted content gets no powerful tools |
| Keep secrets out of prompts | The model cannot leak what it never saw |
| Careful output handling | Do not auto-render model-written links or images; escape output before it reaches another system |
| Log and alert | Record refused tool calls; review them |
| Test it | Keep a small set of injection attempts in your eval and run it on every release |

A tiny sketch of "policy in code" (the model asks; your function decides):

```python
ALLOWED_DOMAINS = {"acme.example"}


def send_email(to: str, body: str) -> str:
    domain = to.rsplit("@", 1)[-1].lower()
    if domain not in ALLOWED_DOMAINS:
        return (
            "refused: recipient is not on the allowlist"  # goes back to Claude as the tool result
        )
    ...  # a real send, behind an approval step
```

Refusals go back to the model as ordinary text. Log them: a burst of refusals is an attack signal.

> [!NOTE]
> **Be honest with the customer:** no defence makes prompt injection impossible today. The claim you can make is *containment*: even if the model is fooled, it cannot do anything the policy in your code does not allow. Say exactly that.

## 5. Least privilege, everywhere

Give every key, role, tool and person the *minimum* needed for the job, and no more. When something goes wrong, the blast radius is the permission set.

| Area | Least-privilege habit |
|---|---|
| **API keys** | One key per environment and per service; spend limits; rotate on a schedule and on every staff change; never in the repo |
| **Data access** | Read-only database role; only the tables and columns needed; row filters per customer |
| **Tools / MCP servers** | Narrow, named operations. See [module 13 · MCP](../modules/13_mcp/README.md): an MCP server is a permission boundary, design it like one |
| **Network** | Outbound allowlist to the gateway or provider only; no open internet from the workload |
| **People** | Access through the customer's SSO groups; no shared accounts; time-boxed access for you |
| **Logs** | No secrets; metadata by default; short retention for any content |
| **Your own access** | Ask for the smallest environment first (sandbox, then pilot); remove yourself at handoff |

> [!TIP]
> Your own access is part of the review. "The vendor engineer has standing admin on production" is a red flag a good reviewer will raise. Offer time-boxed, logged access before they ask.

## 6. PII in practice (without legal claims)

Whatever rules apply to the customer, the engineering habits are the same:

1. **Know what you hold.** Classify fields in the data inventory.
2. **Send less.** Only what the model needs. The best privacy control is not sending the field.
3. **Redact before sending.** Replace identifiers with tokens, call the model, restore after if needed.
4. **Test redaction with seeded fakes.** Insert fake card numbers and names into test data; assert they never reach the logs or the prompt.
5. **Keep PII out of logs and eval sets** unless there is a documented reason, an owner and a retention date.
6. **Use synthetic data** for development and demos wherever you can.

Ask the customer's privacy lead early: "Which fields are off-limits for any third-party processor, and which need extra approval?" Their answer shapes the architecture.

## ✅ Checkpoint

<details>
<summary><b>1.</b> The customer asks, "How long does the provider keep our prompts?" What do you do?</summary>

Do not answer from memory. Say it is a policy question, ask your security/privacy team for the current written answer, and send it with the date and source. Also show what *you* control: what you send, what you log, and your own retention.
</details>

<details>
<summary><b>2.</b> What three ingredients make prompt injection dangerous, and which one is easiest to remove?</summary>

Access to private data, exposure to untrusted content, and a way to communicate outwards. Often the easiest to remove is the outbound channel: no free-form email or URL calls, recipient allowlist, or human approval for sends.
</details>

<details>
<summary><b>3.</b> Why must "only email @acme.example addresses" live in code and not in the system prompt?</summary>

A prompt is a request the model may ignore, especially if injected text argues against it. Code is enforced regardless of what the model decides. The model's tool call is a *proposal*; your function is the policy.
</details>

<details>
<summary><b>4.</b> Name three items for a security-review pack that you can produce yourself.</summary>

The data-flow diagram with trust boundaries, the data inventory, the access model (who and what can read or write, enforced how), the secrets and rotation story, the logging story, and your injection and leakage test results.
</details>

## 🧭 Field notes

- **Draw before you are asked.** A data-flow diagram in week 1 is the cheapest trust you will ever buy.
- **Know the owners.** Keep a list: who answers retention questions, who answers contract questions, who books reviews. Half of the skill is routing.
- **Smaller data, smaller risk.** When in doubt, send fewer fields. Many security conversations end when you say "we never send that field".
- **Treat every document as hostile.** Even your best customer's inbox contains something an attacker wrote.
- **Write unknowns down.** An open question with an owner and a date is a plan. An unspoken one is a delay.

## ➡ Next

[07 · Deploying in customer environments](07-deploying-in-customer-environments.md): VPCs, proxies, gateways, SSO, secrets, on-call and rollback: the realities of running your system in someone else's network.
