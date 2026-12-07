# 03 · The FDE skills map

> **Time:** ~40 min, plus 20 min for the self-assessment · **Pairs with:** every module and engagement · **Code needed:** none
>
> 🎬 One animated ladder below. 📝 A copy-and-paste self-assessment you can keep in a notes file.

## 🎯 After this you can

- list the technical and non-technical skills an FDE needs, and find where this course teaches each
- score yourself honestly on a 1 to 4 scale, with evidence instead of vibes
- pick your next two or three skills to work on, and say what "better" would look like
- place yourself on a five-rung ladder, and say what the next rung requires
- know what to learn *after* this course

> [!NOTE]
> **Why it matters:** an engagement lead asks "who can run discovery with this customer next week?" The honest answer comes from knowing your skill levels, not from your job title. Strong engineers often overrate discovery and underrate writing. A self-assessment makes the gap visible while it is cheap to fix.

---

## 1. The map

```mermaid
mindmap
  root((FDE skills))
    Technical
      Python and data
      LLM craft
      Production
      Security basics
      Environments
    Customer
      Discovery
      Scoping
      Communication
      Stakeholders
    Delivery
      Risk and planning
      Handoff
      Product feedback
      Self management
```

Three clusters, and an FDE needs *all three*. A great builder with no customer skills gets stuck in week 1. A great communicator with no technical depth gets stuck in week 4.

## 2. Technical skills, and where you learn each

| ID | Skill | Why an FDE needs it | Where in this course | Proof you have it |
|---|---|---|---|---|
| **T1** | Python fluency | every customer integration; you read their scripts too | [01 · Python for TS devs](../modules/01_python_for_ts_devs/README.md) | you wrote a 100-line CLI without help |
| **T2** | Types and validation | untrusted data in, trusted data out | [02 · Types & Pydantic](../modules/02_types_and_pydantic/README.md) | a schema that rejects bad input with a clear error |
| **T3** | Files, config, errors, logs | everything runs on someone else's machine | [03 · Files, errors, CLI](../modules/03_files_errors_cli/README.md) | a tool that fails with a useful message |
| **T4** | HTTP and async | APIs, rate limits, timeouts, concurrency | [04 · HTTP & async](../modules/04_http_and_async/README.md) | a client with timeouts, backoff and a semaphore |
| **T5** | Testing | you will change code you cannot run daily | [05 · Testing](../modules/05_testing/README.md) | tests that fail first, then pass |
| **T6** | Messy data and SQL | customer data is never clean | [06 · Data & SQL](../modules/06_data_and_sql/README.md) | an idempotent load of a dirty CSV |
| **T7** | Claude API mechanics | the layer you debug on a call | [07 · Claude API basics](../modules/07_claude_api_basics/README.md) | explain `stop_reason`, usage and cost from a response |
| **T8** | Prompting and structured output | reliable machine-readable results | [08 · Prompting](../modules/08_prompting_and_structured_output/README.md) | a prompt plus a schema that survives 50 odd inputs |
| **T9** | Tool use and agents | actions in customer systems | [09 · Tools & agents](../modules/09_tool_use_and_agents/README.md) | an agent loop with guardrails and a human gate |
| **T10** | Retrieval and grounding | answers from the customer's documents | [10 · RAG](../modules/10_rag/README.md) | answers with citations; refusal when unsupported |
| **T11** | Evals | the evidence behind every claim | [11 · Evals](../modules/11_evals/README.md) | a labelled set, a grader, a regression gate |
| **T12** | Production LLM engineering | cost, caching, reliability, safety | [12 · Production LLM](../modules/12_production_llm/README.md) | a cost estimate and a prompt-injection test |
| **T13** | MCP and integrations | connect models to customer systems safely | [13 · MCP](../modules/13_mcp/README.md) | a small server exposing one read-only tool |
| **T14** | Serving and deploying | a service someone else can run | [14 · Serving & deploying](../modules/14_serving_and_deploy/README.md) | a containerised service with auth and a health check |
| **T15** | Security and privacy basics | every customer asks | [06 · Security](06-security-privacy-compliance.md), module 12 | a data-flow diagram and honest answers to ten questions |
| **T16** | Environments and networking | proxies, gateways, private networks | [07 · Deploying](07-deploying-in-customer-environments.md) | you can debug "cannot reach the API" from a ladder |

## 3. Non-technical skills, and where you learn each

| ID | Skill | Why an FDE needs it | Where in this course | Proof you have it |
|---|---|---|---|---|
| **N1** | Discovery interviewing | the real problem is never the first one | [04](04-discovery-and-scoping.md), [simulator](simulations/README.md), [engagement 01](../engagements/01_support_triage/README.md) | 85+ on a roleplay with no landmines |
| **N2** | Scoping and estimation | the line between a win and a death march | [04](04-discovery-and-scoping.md), [one-page-scope](templates/one-page-scope.md) | a one-page scope someone else could execute |
| **N3** | Written communication | status, scope, decisions: you live in writing | [05](05-stakeholders-and-communication.md), [status-update](templates/status-update.md) | a weekly update read in 30 seconds |
| **N4** | Demos and presenting | trust is built in the room | [05](05-stakeholders-and-communication.md), [demo-script](templates/demo-script.md) | a recorded demo that includes a planned failure |
| **N5** | Expectations, bad news, saying no | LLMs are non-deterministic; customers are not used to it | [05](05-stakeholders-and-communication.md) | a written heads-up with evidence and options |
| **N6** | Stakeholders and decisions | who decides, who vetoes, who is affected | [05](05-stakeholders-and-communication.md) | a stakeholder map for an engagement |
| **N7** | Risk and planning | surprises are cheaper in week 1 | [02](02-the-engagement-lifecycle.md), [risk-register](templates/risk-register.md) | a register with owners and dates |
| **N8** | Handoff and teaching | the project is not done until they own it | [08](08-handoff-and-enablement.md), [handoff-checklist](templates/handoff-checklist.md) | a runbook a stranger can follow |
| **N9** | Product feedback | what you see in the field improves the product | [09](09-feedback-to-product.md) | a bug report a stranger can reproduce |
| **N10** | Self-management | context switching and ambiguity are the job | [01](01-what-is-an-fde.md) | a weekly routine you keep for a month |
| **N11** | Domain curiosity | support, finance, insurance: you learn a new one every project | engagements [01](../engagements/01_support_triage/README.md), [02](../engagements/02_invoice_extraction/README.md), [03](../engagements/03_policy_qa/README.md) | you can explain the customer's job to a stranger |

## 4. The self-assessment rubric (1 to 4)

Score each skill with **evidence**, not with how you feel. If you cannot point to something you made or did, round down.

| Score | Name | What it means | Typical evidence |
|---|---|---|---|
| **1** | Aware | You can define it and recognise it. You need step-by-step help to do it. | you read the guide or module |
| **2** | Guided | You can do it with a reference open or a mentor nearby. You know the common mistakes. | the exercises pass; a roleplay scored 40 to 65 |
| **3** | Independent | You do it unaided on a realistic task, explain the trade-offs, and notice errors in someone else's work. | a finished engagement deliverable; a roleplay scored 85+ |
| **4** | Leads | You have done it under pressure with a real customer, taught someone else, and could set the team's standard. | a real project; a teaching session; a review of someone else's scope |

Be strict with yourself on the 3. A 3 means *unaided on a realistic task*. Passing exercise tests with a solution open is a 2.

### Copy this into your notes file

Paste this into `fde-notes.md` (it is yours; keep it out of any public repo if it includes real employer details). Replace `_` with a score, and fill in the evidence and next step.

```markdown
# FDE self-assessment, <date>
Scale: 1 aware, 2 guided, 3 independent, 4 leads (3 = unaided on a realistic task)

## Technical
| ID | Skill | Score | Evidence (link or sentence) | Next step |
|---|---|---|---|---|
| T1 | Python fluency | _ | | |
| T2 | Types and validation | _ | | |
| T3 | Files, config, errors, logs | _ | | |
| T4 | HTTP and async | _ | | |
| T5 | Testing | _ | | |
| T6 | Messy data and SQL | _ | | |
| T7 | Claude API mechanics | _ | | |
| T8 | Prompting and structured output | _ | | |
| T9 | Tool use and agents | _ | | |
| T10 | Retrieval and grounding | _ | | |
| T11 | Evals | _ | | |
| T12 | Production LLM engineering | _ | | |
| T13 | MCP and integrations | _ | | |
| T14 | Serving and deploying | _ | | |
| T15 | Security and privacy basics | _ | | |
| T16 | Environments and networking | _ | | |

## Customer and delivery
| ID | Skill | Score | Evidence (link or sentence) | Next step |
|---|---|---|---|---|
| N1 | Discovery interviewing | _ | | |
| N2 | Scoping and estimation | _ | | |
| N3 | Written communication | _ | | |
| N4 | Demos and presenting | _ | | |
| N5 | Expectations, bad news, saying no | _ | | |
| N6 | Stakeholders and decisions | _ | | |
| N7 | Risk and planning | _ | | |
| N8 | Handoff and teaching | _ | | |
| N9 | Product feedback | _ | | |
| N10 | Self-management | _ | | |
| N11 | Domain curiosity | _ | | |

## Reflection
- My three lowest scores: ...
- My two highest: ...
- The one skill I will raise by one point in the next four weeks: ...
- How I will know (a specific artifact): ...
```

### How to read your result

| If your pattern is | It probably means | Do next |
|---|---|---|
| T high, N low | classic strong engineer; discovery and writing are the gap | [04](04-discovery-and-scoping.md), three roleplays, write a status update every Friday |
| T low, N high | good with people; need builder credibility | modules [07](../modules/07_claude_api_basics/README.md) to [11](../modules/11_evals/README.md), then engagement 01 |
| all around 2 | normal at the start | follow the [reading order](README.md#3-reading-order-interleaved-with-the-coding-modules); re-score after each engagement |
| spiky: a few 4s, rest 1s | you will be great in one phase and a liability in another | pair with someone strong where you are weak; fix the 1s first |

Reassess at **three moments**: now, after module 11, and after your first full engagement. The change is the interesting number.

## 5. What to learn next: the ladder

![A ladder for FDE skills](assets/fde-skills-ladder.svg)

1. **L0** is the floor: Python, HTTP, tests, messy data (modules 00-06). You are most of the way here.
2. **L1:** given a clear spec, you can build and test an LLM feature (modules 07-09).
3. **L2:** you can run a call, write a scope, and ship something measured by an eval (modules 07-11 + guides 04 and 05).
4. **L3:** you own one customer, discovery to handoff, and they are still happy months later (engagements 01-03, then a real one).
5. **L4:** you spot patterns across customers and change what the product does.

What each rung roughly asks of your scores (a heuristic, not a law):

| Rung | You can show | Skills at 3 or higher |
|---|---|---|
| **L1** | LLM features built from a spec, with tests | T1, T2, T5, T7, T8 |
| **L2** | a signed scope and an eval on a thin slice | add T9 or T10, T11, N1, N2, N3 |
| **L3** | one full engagement, handed off | add T12, T14, T15, T16, N4, N5, N7, N8 |
| **L4** | patterns reported and acted on; others coached | add N6, N9, and a score of 4 in at least two skills |

### Beyond this course

The course gives you the foundation. These are the next things to add as the work asks for them; none are mandatory, and none are the same as being good at the basics.

| Topic | Why it shows up on real projects | A good way to start |
|---|---|---|
| Fine-tuning, distillation, and when *not* to | customers ask for it first; it is rarely the right first step | build a baseline eval first; only consider it if prompts and retrieval plateau |
| Vector databases and hybrid search at scale | retrieval grows past a toy index | extend [module 10](../modules/10_rag/README.md) with a larger corpus and measure recall |
| Observability and tracing for LLM apps | you need to see inside a failing chain | add trace ids and token counts to your engagement 01 handler |
| Cloud networking and identity | private networks and single sign-on gate every deployment | read the [deployment guide](07-deploying-in-customer-environments.md); build a small proxied setup locally |
| A second language the customer uses | you will read and extend their code | pick the one your target customers use (often Java, Go or C#) |
| Frontend basics | an internal tool needs a human interface to be adopted | you already know TypeScript: build a minimal review UI for an engagement |
| Domain knowledge | support, finance and insurance rules shape every design | read the regulations *summaries* a customer sends you; ask your customer expert to explain a case |
| Teaching and facilitation | handoff is training | run a live session on one module for a friend |

## ✅ Checkpoint

<details>
<summary><b>1.</b> You scored yourself 3 on "Evals" because the exercise tests pass. What is wrong with that score?</summary>

A 3 means *unaided on a realistic task*. Passing exercise tests is guided practice, so a 2. A 3 would be building an eval for a new problem without a solution open: a labelled set, a grader, and an honest statement of its limits.
</details>

<details>
<summary><b>2.</b> Your pattern is T high, N low. Name three concrete things to do this month.</summary>

Run all three roleplay personas and aim for 85 or more with no landmines; write a one-page scope for each from your notes; send a weekly written status update to a friend or mentor, even for a personal project. Re-score N1, N2 and N3 afterwards.
</details>

<details>
<summary><b>3.</b> Why is there a proof column for every skill?</summary>

Because customers and hiring managers trust artifacts, not claims, and because it stops self-assessment from becoming a mood. The "proof" also becomes your portfolio ([10](10-career-and-interviews.md)).
</details>

<details>
<summary><b>4.</b> When should you re-run the assessment?</summary>

Now, after module 11 (when you can build with evals), and after your first full engagement. The change between runs is the signal.
</details>

## 🧭 Field notes

- **Nobody is a 4 at everything.** The best teams combine strengths. Know yours, and ask for help on your 1s.
- **Writing is the most underrated FDE skill.** Almost every phase produces a document someone else must understand.
- **A skill you have not used in three months is a 2.** Rate your current state, not your best day.
- **The cheapest improvement is repetition under mild pressure.** Three roleplay calls beat one long reading session.
- **Ask your manager for the rubric they use.** Companies have their own; align your self-assessment to theirs.

## ➡ Next

[04 · Discovery and scoping](04-discovery-and-scoping.md): how to run the first call, ask better questions and write a scope you can be held to. Back to the [fde hub](README.md).
