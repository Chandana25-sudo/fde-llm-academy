# 02 · The engagement lifecycle

> **Time:** ~1 h · **Pairs with:** [engagement 01 · Support triage](../engagements/01_support_triage/README.md), the [templates](templates/discovery-call-notes.md) · **Code needed:** none
>
> 🎬 One animated lifecycle diagram. 🗺 Use this page as the map; the other guides zoom in on each phase.

## 🎯 After this you can

- name the seven phases of an engagement and say what "done" means for each
- list the artifact you should produce in each phase, and open the matching template
- recognise the common failure mode of a phase *before* it becomes a crisis
- draw a realistic 10-week plan and say where the real risks sit
- explain why the loop restarts at the end, and what that means for how you leave a project

> [!NOTE]
> **Why it matters:** in week 7 a customer says "we thought this was going live Friday". Your build is fine. What nobody planned was the security review, the allowlist request and the on-call rota. The lifecycle is the map that shows those items *in week 1*. Most project failures are not bad code; they are a phase nobody realised they were in.

---

## 1. The loop

![The engagement lifecycle](assets/fde-lifecycle.svg)

1. **Discovery:** understand the workflow, the data, the people and what success means.
2. **Scoping:** write one page with a metric, a deadline and explicit non-goals. Get it signed.
3. **Build:** the thinnest end-to-end slice first, then improve it against real examples.
4. **Eval:** prove it works on data you did not tune on, and agree the bar to ship.
5. **Deploy:** in their environment, with secrets, logging, a rollback plan and a runbook.
6. **Handoff:** their team can run, debug and change it without you in the room.
7. **Expand:** what you learned is the discovery for the next use case. The loop restarts.

Two things the picture hides:

- **The phases overlap.** Eval runs the whole way through build. Security conversations start in discovery. Deployment planning starts the day you learn they are on a private network.
- **You go backwards.** A failed eval sends you to build, or to scoping ("this target is not realistic"). That is the system working, not a failure.

## 2. The phases at a glance

| Phase | Goal | You talk to | Artifacts (templates) | You can leave when |
|---|---|---|---|---|
| **1 Discovery** | understand the real problem | sponsor, end users, IT and security | [discovery-call-notes](templates/discovery-call-notes.md), first [risk-register](templates/risk-register.md) | you can state the problem, the metric and the constraints in your own words and they agree |
| **2 Scoping** | agree what you will and will not do | sponsor, procurement | [one-page-scope](templates/one-page-scope.md), [sow-lite](templates/sow-lite.md), [eval-plan](templates/eval-plan.md) (draft) | a named person signed the scope |
| **3 Build** | a working slice, then a better one | end users, integration engineers | [status-update](templates/status-update.md) weekly, [demo-script](templates/demo-script.md), a decision log | the slice runs end to end on realistic data |
| **4 Eval** | evidence it works (or does not) | domain experts (labelling), sponsor | [eval-plan](templates/eval-plan.md), the eval report | it meets the agreed bar on data you did not tune on |
| **5 Deploy** | running in their world | IT, security, on-call owner | [runbook](templates/runbook.md), security pack, rollout and rollback plan | it runs in their environment, monitored, rollback tested |
| **6 Handoff** | they own it | their engineers, trainers, users | [handoff-checklist](templates/handoff-checklist.md), docs, training | their team ran a fire drill without you |
| **7 Expand** | learn, report, find the next thing | sponsor, other teams, your product team | success review, [postmortem](templates/postmortem.md), product feedback ([09](09-feedback-to-product.md)) | the sponsor signed off the outcome; next steps are on paper |

## 3. A realistic 10-week shape

Not every engagement is ten weeks, but the proportions are instructive: **discovery and scoping are short; eval and deploy are longer than people expect; handoff starts early.**

```mermaid
gantt
    title A 10-week engagement, typical proportions
    dateFormat  YYYY-MM-DD
    axisFormat  Week %W
    section Customer-facing
    Discovery                     :done, d1, 2026-01-05, 7d
    Scoping and sign-off          :done, d2, 2026-01-12, 7d
    Status updates and demos      :active, d3, 2026-01-19, 49d
    section Build and prove
    Build the thin slice          :b1, 2026-01-19, 21d
    Improve against real data     :b2, 2026-02-09, 21d
    Eval, continuous              :e1, 2026-01-26, 42d
    section Land it
    Security review, in parallel  :s1, 2026-01-12, 35d
    Deploy and rollout            :p1, 2026-02-23, 14d
    Handoff and training          :h1, 2026-03-02, 14d
```

The long bar to notice is the **security review**. It starts in week 2 and often decides the date. If you only learn about it in week 7, your plan was wrong, not unlucky ([06](06-security-privacy-compliance.md)).

## 4. Gates: the decisions between phases

A *gate* is a point where someone with authority says yes, no, or "change it". Good engagements name the gates in the scope.

```mermaid
flowchart LR
    D["Discovery"] --> G1{"Real problem<br/>with a measurable outcome?"}
    G1 -->|"no"| X1["Stop or reframe"]
    G1 -->|"yes"| S["Scoping"]
    S --> G2{"Scope signed?"}
    G2 -->|"no"| S
    G2 -->|"yes"| B["Build"]
    B --> E["Eval"]
    E --> G3{"Bar met on<br/>held-out data?"}
    G3 -->|"no"| B
    G3 -->|"yes"| P["Deploy"]
    P --> G4{"Security approved<br/>and rollback tested?"}
    G4 -->|"no"| P
    G4 -->|"yes"| H["Handoff"]
    H --> G5{"Fire drill passed<br/>by their team?"}
    G5 -->|"no"| H
    G5 -->|"yes"| X["Expand"]
```

Notice what is *not* a gate: "the code is finished". Customers do not experience your code; they experience a working outcome that they trust.

## 5. Phase by phase

Each phase: what really happens, what you produce, and how it commonly goes wrong. The failure tables are the most valuable part; skim them before each phase starts.

### 5.1 Discovery

What happens: calls with the sponsor and the people who do the work; a look at real data; a first list of risks. Details and a question bank are in [04](04-discovery-and-scoping.md).

| Failure mode | Early warning sign | What to do |
|---|---|---|
| **Solution before problem** ("we want a chatbot") | the first request is a technology | ask what they would do with it on Monday; ask for a real example |
| **Only the sponsor is heard** | nobody from the front line has spoken | ask to shadow a user for an hour |
| **No sample data** | "we will send some next week", twice | make a small real sample a condition of scoping |
| **An unmeasurable goal** ("make support better") | no number appears in the call | ask "how will you know?" and "what is the number today?" |
| **Hidden stakeholders** | a person with a veto appears in week 4 | ask in call one: "who else has to say yes?" |

### 5.2 Scoping

What happens: you turn what you heard into a one-page scope with a measurable success criterion, explicit non-goals, assumptions and dependencies; sometimes a plain-English SOW ([sow-lite](templates/sow-lite.md)). The art is in [04](04-discovery-and-scoping.md#7-writing-the-one-page-scope).

| Failure mode | Early warning sign | What to do |
|---|---|---|
| **A wish list instead of a scope** | everything is "in" | force a v1 line: "what is the smallest version that moves the metric?" |
| **No non-goals** | scope grows weekly | write at least three "we will not" items |
| **Success is vague** | words like "better", "faster" | metric, baseline, target, date, how measured |
| **Dependencies off the timeline** | no mention of access, data, security review | list them with owners and dates |
| **No change process** | "can you also..." is answered with yes | one line: "changes go through a change request; here is how" |

### 5.3 Build

What happens: the **thinnest end-to-end slice** first: input in, working output out, even if crude. Then iterate against real examples. Weekly status updates and a demo every week or two. See modules [07](../modules/07_claude_api_basics/README.md) to [10](../modules/10_rag/README.md) for the techniques.

| Failure mode | Early warning sign | What to do |
|---|---|---|
| **Breadth before depth** | three half-finished features | cut to one slice that runs end to end |
| **Prompt tinkering with no eval** | "it feels better" | build the eval set first; change one thing at a time |
| **No real data** | everything runs on invented examples | escalate in writing; scope a risk if it stays unresolved |
| **Custom everything** | you are rebuilding a library | prefer boring, supported tools; write down why you built custom |
| **Happy-path demos** | no failure is ever shown | add a planned failure ([05](05-stakeholders-and-communication.md)) |

### 5.4 Eval

What happens: you build a labelled set with the customer's experts, define metrics and a bar, run it often, read the failures, and decide what to fix. At the end, a held-out run decides whether you ship. Teaches: module [11](../modules/11_evals/README.md); plan it with [eval-plan](templates/eval-plan.md).

| Failure mode | Early warning sign | What to do |
|---|---|---|
| **Tuning on the test set** | results climb steadily and then collapse on new data | keep a held-out set you never look at |
| **A tiny labelled set** | 40 examples, "95% accurate" | say how wide the error bars are; ask for 300+ |
| **Unvalidated judge** | an LLM grades and nobody checked the grader | compare the judge to human labels on a sample |
| **Measuring what is easy** | the metric is not the customer's | tie at least one metric to the success criterion |
| **No baseline** | nobody knows how the current process performs | measure the human baseline on the same set |

### 5.5 Deploy

What happens: get it running in *their* environment: network, identity, secrets, logging, monitoring, change control, rollback. Details in [07](07-deploying-in-customer-environments.md) and [06](06-security-privacy-compliance.md); modules [12](../modules/12_production_llm/README.md), [13](../modules/13_mcp/README.md) and [14](../modules/14_serving_and_deploy/README.md) teach the engineering.

| Failure mode | Early warning sign | What to do |
|---|---|---|
| **First contact with their network at deploy time** | "we will figure out the proxy later" | test connectivity from their environment in week 2 |
| **Secrets in code or in a chat** | a key pasted in a ticket | rotate it, then use their secrets store |
| **No rollback** | "we will just fix it forward" | write and *test* the rollback before go-live |
| **Nobody on call** | the runbook says "ask the FDE" | name an owner and a backup, with their agreement |
| **Cost surprises** | the bill arrives before the dashboard | log token usage from day one ([module 07](../modules/07_claude_api_basics/README.md)) |

### 5.6 Handoff

What happens: transfer ownership. The code, the eval set, the runbook, the training, the dashboards, the relationship with product. The goal is that a person who was never in the project can operate the system. See [08](08-handoff-and-enablement.md) and the [handoff-checklist](templates/handoff-checklist.md).

| Failure mode | Early warning sign | What to do |
|---|---|---|
| **Handoff in the last week** | the plan appears at week 9 | start in week 5; hand over pieces as they stabilise |
| **Docs only you can read** | shorthand, undefined acronyms | have someone outside the project follow them cold |
| **No named owner** | "the team will own it" | one name, one backup, written down |
| **Eval set left behind** | the labelled data is on your laptop | move it into their storage, with ownership |
| **Training is a recording** | nobody asked questions | a live session per audience; a fire drill |

### 5.7 Expand

What happens: a success review against the original metric, a retrospective, product feedback, and a conversation about what to do next. The next use case starts with discovery, but you now start with trust and a lot more context. See [08](08-handoff-and-enablement.md#7-expansion-without-the-sales-voice), [09](09-feedback-to-product.md) and the [postmortem](templates/postmortem.md).

| Failure mode | Early warning sign | What to do |
|---|---|---|
| **Expanding a thing that does not work yet** | new asks arrive while the first project is shaky | finish and prove v1 before scoping v2 |
| **Sounding like a salesperson** | every call ends with an upsell | bring evidence and let the customer ask |
| **No success review** | the project just fades | schedule it at scoping time, in the scope |
| **No retrospective** | the same mistakes next quarter | write the postmortem within two weeks |
| **Learnings stay in your head** | product team does not know | file the reports ([09](09-feedback-to-product.md)) |

## 6. Artifacts: what to produce, and when

| Artifact | Phase | Reader | Why it exists |
|---|---|---|---|
| [discovery-call-notes](templates/discovery-call-notes.md) | 1 | you, your manager | the shared memory of what was said |
| [risk-register](templates/risk-register.md) | 1 onward | sponsor, security, you | risks with owners instead of anxieties |
| [one-page-scope](templates/one-page-scope.md) | 2 | sponsor (signs), users | the thing you will be measured against |
| [sow-lite](templates/sow-lite.md) | 2 | sponsor, procurement | who does what, by when, what is out |
| [eval-plan](templates/eval-plan.md) | 2 draft, 4 final | sponsor, domain experts | what "works" means, and how we will know |
| [status-update](templates/status-update.md) | 3 onward | sponsor | trust, in 30 seconds a week |
| [demo-script](templates/demo-script.md) | 3 onward | the audience | evidence, not performance |
| [runbook](templates/runbook.md) | 5 | on-call engineer | what to do when it breaks |
| [handoff-checklist](templates/handoff-checklist.md) | 6 | customer owner | what must be true before you leave |
| [postmortem](templates/postmortem.md) | 7 | you, your team, product | how the next one goes better |

```mermaid
flowchart TD
    N["Discovery notes"] --> SC["One-page scope"]
    N --> RR["Risk register"]
    SC --> SOW["SOW-lite"]
    SC --> EP["Eval plan"]
    EP --> ER["Eval report"]
    SC --> SU["Weekly status updates"]
    ER --> DS["Demo script"]
    RR --> RB["Runbook"]
    ER --> HC["Handoff checklist"]
    RB --> HC
    HC --> PM["Postmortem"]
    PM --> FB["Product feedback"]
```

## 7. How the engagements map to the lifecycle

| Engagement | What it emphasises |
|---|---|
| [01 · Support triage](../engagements/01_support_triage/README.md) | the whole lifecycle once, including discovery notes, scope, eval, runbook and handoff |
| [02 · Invoice extraction](../engagements/02_invoice_extraction/README.md) | build and eval on messy documents; field-level metrics |
| [03 · Policy Q&A](../engagements/03_policy_qa/README.md) | grounding and refusal; a customer for whom security and compliance are the hard part |

Try the discovery phase first: `uv run academy roleplay acme-support` ([the simulator](simulations/README.md)).

## ✅ Checkpoint

<details>
<summary><b>1.</b> It is week 2 and the sponsor asks "when does it go live?" What do you need to know before answering?</summary>

The date of the security review and its lead time, how they allow outbound access (proxy, gateway, allowlist), who approves a production change, and who will be on call. These are the long poles; the build usually is not.
</details>

<details>
<summary><b>2.</b> Why does the lifecycle say "eval" runs through the whole build phase and not only at the end?</summary>

Because without a repeatable measurement you cannot tell whether a change helped. A final eval tells you *whether* you pass; a continuous eval tells you *what to fix*, and keeps you honest about regressions.
</details>

<details>
<summary><b>3.</b> What are the three signs that handoff started too late?</summary>

The plan first appears in week 9 or later; the runbook is written only by you and only you can follow it; no named customer owner exists. Start in about week 5, handing over pieces as they stabilise.
</details>

<details>
<summary><b>4.</b> Your eval fails the bar in week 7. Which phase do you go back to, and what do you tell the sponsor?</summary>

Usually build (improve the slice) or scoping (renegotiate the bar or the scope). Tell the sponsor the same day, with the numbers, the likely cause, two options and your recommendation ([05 · bad news](05-stakeholders-and-communication.md#4-delivering-bad-news)).
</details>

## 🧭 Field notes

- **Put the security review on the plan in week 1.** It is the most common reason a date slips.
- **A thin slice in week 2 beats a perfect design in week 4.** A running ugly thing teaches faster than a diagram.
- **Name the owner of everything.** "The team" is not an owner.
- **Treat the postmortem as part of the project.** If it is optional, it will not happen.
- **Phases are conversations, not documents.** The documents are the receipts.

## ➡ Next

[03 · Skills map](03-skills-map.md): which skills each phase needs, where this course teaches them, and a self-assessment. Back to the [fde hub](README.md).
