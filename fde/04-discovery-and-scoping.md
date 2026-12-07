# 04 · Discovery and scoping

> **Time:** ~1.5 h, plus ~30 min per roleplay call · **Pairs with:** [modules 07-08](../modules/07_claude_api_basics/README.md), [engagement 01](../engagements/01_support_triage/README.md), the [simulator](simulations/README.md) · **API key:** not required
>
> 🎬 One animated call diagram. 🎙 Practise with `uv run academy roleplay acme-support`.

## 🎯 After this you can

- run a discovery call with a clear structure and leave with what you need
- ask from a bank of questions across seven areas: workflow, data, users, success metric, risk, constraints, existing systems
- decide whether a problem is a good fit for an LLM, honestly
- run a 60-minute feasibility check before you promise anything
- write a one-page scope with a measurable success criterion and explicit non-goals
- know when a one-page scope is enough and when you need a statement of work

> [!NOTE]
> **Why it matters:** the sponsor says "we want an AI assistant for support." Three weeks later you learn that the real pain is a refund process that needs four approvals, the labelled data is 40 tickets, and the security review takes six weeks. All of that was knowable on call one. Discovery is the cheapest phase of the project and the one where the biggest mistakes are made, because they feel like progress ("great call, they loved it").

---

## 1. What discovery is for

Discovery is not requirements gathering. It is **finding out whether there is a real, measurable, feasible problem, and what the smallest useful first step is.** You leave with seven things:

```mermaid
mindmap
  root((Discovery))
    Workflow
      how it works today
    Data
      what exists, how clean
    Users
      who, how they feel
    Success metric
      a number and a baseline
    Risk
      cost of a wrong answer
    Constraints
      time, money, security
    Existing systems
      where it plugs in
```

If you leave a call without a number, a real example, and the name of the next person to talk to, the call was a conversation, not discovery.

## 2. Before the call

Twenty minutes of prep is worth more than the first twenty minutes of the call.

| Do | Why |
|---|---|
| Read everything they sent and note numbers, verbs and "not negotiable" phrases | the email is your first scope draft |
| Look up their product, their public docs, how their support or finance team is described | you can ask smarter questions and sound like a colleague |
| Write your top three questions and your three "must leave with" items | a call without goals drifts |
| Ask who else should join: the sponsor *and* someone who does the work | the sponsor tells you why; the user tells you how |
| Ask for 5 to 10 real, redacted examples beforehand | you can look at the data while you talk |
| Open [discovery-call-notes](templates/discovery-call-notes.md) and fill in the header | you are not inventing structure live |
| Decide who takes notes | you cannot interview well and type well |

> [!TIP]
> Send a three-line agenda the day before: "Goal: understand your workflow and what success looks like. We will cover: how it works today, the data, and constraints. Please bring: one real example." Customers love a call that has a shape.

## 3. Running the call

![Anatomy of a good discovery call](assets/fde-discovery-call.svg)

1. Start with the outcome: ask the sponsor for a number, not an adjective.
2. A real answer is something you can measure before and after.
3. Then ask the person who does the work for one real example, start to finish.
4. The workaround mentioned in passing is often the real problem.
5. Restate what you heard. Misunderstandings are cheapest to fix in this minute.
6. Close by promising a written scope with success criteria and explicit non-goals.

A 45-minute shape that works:

| Minutes | Part | What you do |
|---|---|---|
| 0-5 | **Open** | thank them, state the goal, confirm the time, ask "what would make this call worth it for you?" |
| 5-10 | **Outcome** | success in their words, then a number, then the baseline |
| 10-30 | **Workflow and data** | walk through one real case; look at real examples; follow the workaround |
| 30-38 | **Risk and constraints** | cost of an error, security, deadline, budget, systems |
| 38-43 | **Say it back** | restate the problem, the metric and the constraints; let them correct you |
| 43-45 | **Close** | next steps with dates: who sends what, when your scope arrives |

Habits that make the difference:

- **Ask for an example, then follow it.** "Walk me through the last time this happened" beats "what are your pain points?"
- **Use silence.** After a good answer, count to four. People fill silence with the true thing.
- **Ask "what else?" once.** Then ask it again.
- **Ask about the bad case.** "Tell me about a ticket that went badly wrong."
- **Do not solve it live.** If you pitch a solution in minute 10, you stop learning.
- **Do not promise numbers.** "I do not know yet; here is how I will find out and when" is a strong sentence.
- **Say it back.** "So if I have this right, the goal is median first response from 5.5 hours to 2, an agent always presses send, and personal data must be redacted before it leaves your account. What did I get wrong?"
- **Write the scope while the call is fresh**, and send it within 48 hours.

> [!WARNING]
> **Avoid these phrases on a first call:** "that is easy", "we can do that", "it will be 95% accurate", "just send us the data". Each one creates an expectation you have not earned.

## 4. The question bank

Not a script: a menu. Pick the ones that fit; ask follow-ups. In the [notes template](templates/discovery-call-notes.md) the same seven areas appear as headings.

### 4.1 Workflow

| Question | Listen for |
|---|---|
| "Walk me through the last time this happened, from arrival to done." | the real steps, not the official ones |
| "Who touches it, in what order, with what tools?" | handoffs, waiting, copy-paste |
| "What happens when it does not fit the usual path?" | exceptions are 20% of cases and 80% of pain |
| "Where does it sit waiting?" | the delay you can actually remove |
| "What is the part everybody hates?" | the high-value, low-risk place to start |
| "How long does each step take, and how do you know?" | whether anyone has a baseline |

### 4.2 Data

| Question | Listen for |
|---|---|
| "Can I see ten real examples, including the worst?" | messiness, languages, attachments |
| "Where does it live, and who can give me access?" | a person, a system, a timeline |
| "Is there history with the right answer attached? Who decided it was right?" | whether there is a ground truth for an eval |
| "What is in it that must not leave your environment?" | personal data, secrets, regulated fields |
| "How is it messy: duplicates, formats, missing fields, languages?" | the cleaning work you will do |
| "Who owns this data, and will they still be here when I leave?" | the handoff problem, early |

### 4.3 Users

| Question | Listen for |
|---|---|
| "Who will use the output, and what do they do with it next?" | the real consumer, not the buyer |
| "How do they feel about this being automated?" | fear of job loss; adoption risk |
| "What would make them trust it? What would make them ignore it?" | design requirements (citations, override, explanations) |
| "Who is the expert I could sit with for an hour?" | your best source of edge cases |
| "How tech-comfortable are they, and what do they use all day?" | where the output must appear |

### 4.4 Success metric

| Question | Listen for |
|---|---|
| "How will you know in 90 days that this worked?" | a number, not an adjective |
| "What is the number today, and who measures it?" | the baseline; its credibility |
| "What is the smallest improvement that would still be worth it?" | the real bar |
| "What would make you say it failed?" | the stop condition |
| "What does the current process cost, in time or money?" | the value, and your cost ceiling |

### 4.5 Risk

| Question | Listen for |
|---|---|
| "What is the worst thing that happens if it gets one wrong?" | the cost of an error: money, safety, trust |
| "What must a human always decide?" | tiers of autonomy |
| "What do auditors, regulators or lawyers care about here?" | records, explanations, retention |
| "Has anyone tried this before? What happened?" | scar tissue, hidden politics |
| "Who might be unhappy if this succeeds?" | a stakeholder you have not met |

### 4.6 Constraints

| Question | Listen for |
|---|---|
| "What is the deadline, and what is driving it?" | a real date or a vague hope |
| "What is a sensible monthly budget to *run* this?" | design ceiling for model costs |
| "Who reviews security and privacy, and how long does it take?" | the critical path |
| "Where must it run: your cloud, your network, a managed gateway?" | deployment shape ([07](07-deploying-in-customer-environments.md)) |
| "What are the volume and latency expectations?" | peaks, real-time or batch |
| "What is off limits?" | model providers, regions, data types |

### 4.7 Existing systems

| Question | Listen for |
|---|---|
| "What systems does this touch, and which is the source of truth?" | where to read and write |
| "Do they have APIs, webhooks or exports? What are the rate limits?" | integration shape and constraints |
| "Who owns each integration, and how busy are they?" | the person whose time you need |
| "How do changes reach production here?" | change management ([07](07-deploying-in-customer-environments.md)) |
| "How do people sign in? Single sign-on?" | identity requirements |
| "What did you try before, and why did it stop?" | the lesson you do not have to pay for |

### Bad question, better question

| Instead of | Ask |
|---|---|
| "What are your pain points?" | "Tell me about the last ticket that went badly wrong." |
| "Do you have data?" | "Can I see ten real examples, including an ugly one?" |
| "Do you want it to be accurate?" | "What does a wrong answer cost you, in dollars or hours?" |
| "Is security important?" | "Who signs off on data leaving your account, and how long does that take?" |
| "Will people use it?" | "Who will use it first, and what would make them stop?" |
| "What do you want the AI to do?" | "What would you do differently on Monday if this worked?" |

## 5. Is this even an LLM problem?

Sometimes the right answer is "not yet" or "not an LLM". Saying so early is a service, and builds trust.

```mermaid
flowchart TD
    A["The customer's problem"] --> B{"Can you write the rule<br/>in a few lines?"}
    B -->|"yes"| R["Write code or a rules table.<br/>No LLM needed"]
    B -->|"no"| C{"Is the input messy language,<br/>documents or images?"}
    C -->|"no"| S["Classic software, search or SQL.<br/>Maybe a model later"]
    C -->|"yes"| D{"Is a wrong answer cheap to<br/>catch or undo?"}
    D -->|"no"| H["LLM drafts or summarises.<br/>A human decides"]
    D -->|"yes"| E{"Can you measure it?<br/>Examples, baseline"}
    E -->|"no"| G["Get a sample and a baseline first.<br/>Then decide"]
    E -->|"yes"| F{"Does volume times cost<br/>beat the current process?"}
    F -->|"no"| N["Not yet. Revisit when volume<br/>or price changes"]
    F -->|"yes"| Y["A good LLM candidate.<br/>Build a thin slice"]
```

| Signals for an LLM | Signals against |
|---|---|
| unstructured language in, structured result out | the answer is a calculation or a lookup |
| humans do it in seconds by "just reading" | the rules are explicit and stable ("if amount over 10,000, escalate") |
| the volume is high enough to feel the pain | very low volume; a person is cheaper |
| errors are catchable (review, a validation rule, a citation) | zero tolerance, no review step, high stakes |
| examples with known answers exist or can be made | no examples, no baseline, no experts to label |
| latency of seconds is fine | single-digit milliseconds are required |

Often the best design **mixes** them: rules for the 60% that are clear-cut, an LLM for the fuzzy middle, a human for the rest. Say so: "LLMs for the part that is truly language; rules for the part that is rules."

## 6. Feasibility checks before you promise anything

An hour of cheap checks. Do them after the call and before you finalise the scope.

| Check | How (10 to 60 minutes) | Green | Red |
|---|---|---|---|
| **Try it on real inputs** | run 30 real examples through a first prompt; read every output | most are plausible; failure modes are describable | outputs are random; the task needs knowledge you do not have |
| **Do experts agree?** | have two people label 20 examples | they agree about 90% of the time | they disagree 40%: the model cannot be "right" |
| **Is there a ground truth?** | where do correct answers come from? | history with decisions, or experts with time | no one can say what "correct" means |
| **Can you get the data?** | name, system, ETA | a named person; a date this week | "we will look into it" |
| **Cost arithmetic** | tokens per call, times calls | well under the stated budget | above the budget with no way to shrink it |
| **Latency** | p95 requirement versus model time | a few seconds is fine | an interactive need under a second |
| **Security path** | data classes, who reviews, how long | the review fits the timeline | the review is longer than the project |
| **Integration** | webhook, API, export exists | a documented path | a screen-scrape or a person re-typing |

A cost check takes two minutes. Using the numbers from [module 07](../modules/07_claude_api_basics/README.md): a ticket with 2,000 input and 500 output tokens on Sonnet 5.5 ($2 and $10 per million tokens) costs 2,000 x $2/M + 500 x $10/M = $0.004 + $0.005 = **$0.009**. For 18,000 tickets a month that is about **$162**. On Opus 5.5 it is twice that. Either fits a $1,500 monthly ceiling, so cost is not the risk; the 40 labelled examples are. (Prices change: check before you quote a customer.)

Finish with a **verdict** you can say out loud:

| Verdict | What you say |
|---|---|
| **Go** | "This is a good fit. Here is the first slice and how we will measure it." |
| **Go with conditions** | "It works if we get 300 labelled examples by week 2 and security approves the data flow by week 5. If not, here is the fallback." |
| **Not yet** | "The data does not exist yet. I suggest a two-week labelling exercise, then we scope again." |
| **Not an LLM problem** | "Rules will do this better and cheaper. Here is why. Here is where an LLM might help later." |

## 7. Writing the one-page scope

Send it within 48 hours of the call, using the [one-page-scope template](templates/one-page-scope.md). One page. If it does not fit, you have two projects.

| Section | What it holds |
|---|---|
| **Problem** | two sentences: who, what is slow or broken, what it costs |
| **What we will build** | one paragraph: a noun and a verb |
| **Success criteria** | metric, baseline, target, how measured, by when |
| **In scope** | a short list |
| **Non-goals** | what you will *not* do (at least three) |
| **Assumptions and dependencies** | access, data, people, reviews, with owners and dates |
| **Milestones** | demo dates, the eval gate, go-live |
| **Risks** | the top three, with mitigations |
| **Sign-off and changes** | who signs; how changes are requested |

### Measurable success criteria

| Weak | Strong |
|---|---|
| "Faster support" | "Median first response from 5 h 40 min to under 2 h by week 10, measured from the helpdesk report" |
| "Accurate triage" | "At least 85% agreement with senior agents on a 300-ticket held-out set, and 100% of security tickets reach a human within 15 minutes" |
| "Less manual work" | "At least half of invoices reach the finance system without a human touch, with no more than 0.5% field errors on a 400-invoice audit sample" |
| "Customers happy" | "No decrease in customer satisfaction score for tickets handled with a draft, compared with the baseline month" |

A good success criterion has a **metric**, a **baseline**, a **target**, a **method** and a **date**. If any is missing, ask for it.

### Non-goals: the scope's best friend

Non-goals are how you say no in advance. They are calm, written, signed and easy to point at in week 6.

> **Non-goals (v1)**
> - No automatic replies to customers: an agent always presses send.
> - No languages other than English; other languages are routed to a person.
> - No changes to the helpdesk configuration or workflows.
> - No model fine-tuning.
> - No real-time chat triage; email and web form only.

Each non-goal should be something a reasonable person might expect to be included. If nobody would ask for it, it is not a non-goal; it is noise.

### Example, filled in

```markdown
# Support triage copilot · scope v1 · 2026-01-16
Customer: Acme Support · Sponsor: Dana Okafor · Owner: <you>

## Problem
Agents read, tag and route every ticket by hand and re-type the same replies.
Median first response is 5 h 40 min; target is 2 h.

## What we will build
A service that tags and prioritises each new ticket and drafts a reply from
help-centre articles, shown to the agent for approval.

## Success criteria
| Metric | Baseline | Target | Measured by | By |
| Tag agreement with senior agents (300-ticket held-out set) | not measured | >= 85% | eval run | wk 6 |
| Security / legal / large-refund tickets reaching a person | unknown | 100% within 15 min | eval + log review | wk 6 |
| Median first response (pilot team) | 5 h 40 min | < 2 h | helpdesk report | wk 10 |

## Non-goals
No auto-send; English only; no helpdesk configuration changes; no fine-tuning.

## Dependencies
300+ labelled tickets (Dana, wk 1) · security review of data flow (Wen Zhao, wk 5)
· integration endpoint (Tomás Herrera, wk 3)

## Changes
Any change to scope or target goes through a short written change request.
```

## 8. When one page is not enough: the SOW

A **statement of work (SOW)** is the plain document that says what will be delivered, by when, by whom, and what is excluded. For a small pilot the signed one-page scope can be enough. For anything with contracts, billing, multiple teams or legal review, your employer will have a process.

The [sow-lite template](templates/sow-lite.md) is a plain-English working agreement you can fill in for the *practical* side: deliverables and acceptance, timeline, who does what, what is not included, how changes work.

> [!IMPORTANT]
> Commercial and legal terms (liability, ownership, payment) are for your employer's and the customer's legal and contracts teams, not for you. Your job is to make the technical parts clear enough that those teams can attach them. If a customer asks you a legal question, say "I will ask the right person and come back to you," and then do.

## 9. Practise

| Do | With |
|---|---|
| Run three calls | `uv run academy roleplay acme-support`, then `globex-logistics`, then `initech-insurance` ([how it works](simulations/README.md)) |
| Take notes live | [discovery-call-notes](templates/discovery-call-notes.md) |
| Write the scope afterwards | [one-page-scope](templates/one-page-scope.md) |
| Compare with a worked example | [engagement 01](../engagements/01_support_triage/README.md) shows the same customer's discovery notes and scope |
| Score yourself | the debrief shows facts you missed and why they matter; re-run until you are at 85+ |

## ✅ Checkpoint

<details>
<summary><b>1.</b> A sponsor says "we want AI for support". What are your first three questions?</summary>

"What would be different on Monday if this worked?" (outcome); "Walk me through the last ticket that went badly" (a real example, the workflow); "How will you know in 90 days, and what is the number today?" (metric and baseline). Everything else follows.
</details>

<details>
<summary><b>2.</b> The customer's problem is "if the invoice total is over 10,000, send it to a second approver". Is it an LLM problem?</summary>

No: it is an explicit rule. Write code. An LLM might help *upstream* (extracting the total from a messy PDF), but the routing rule should be deterministic and tested.
</details>

<details>
<summary><b>3.</b> The success criterion reads "improve accuracy". Rewrite it.</summary>

Name a metric (agreement with senior agents on a held-out labelled set), a baseline (what current agents or the current process get), a target (for example at least 85%), how it is measured (who labels, which set, which script) and a date (end of week 6).
</details>

<details>
<summary><b>4.</b> Why should a scope include non-goals, and how many?</summary>

They are the cheapest way to prevent scope creep: written, agreed and easy to point at. At least three, each of which a reasonable person might otherwise expect to be included.
</details>

<details>
<summary><b>5.</b> The customer asks "can you guarantee 95% accuracy?" What do you say?</summary>

"I cannot promise a number before I have measured it on your data. Here is how I will find out: a labelled set of about 300 examples, an eval by week 3, and a clear bar we agree on together. If we cannot reach it, we change the design, the scope, or the bar, and I will tell you early."
</details>

## 🧭 Field notes

- **The first call is for listening.** The best discovery calls feel, to the customer, like being understood.
- **Always get one real example in your hands.** Opinions about a process are weaker than a ticket or an invoice.
- **Find the person who does the work.** The sponsor knows why; the user knows how. You need both.
- **Name the unknowns.** "We do not know who owns the labels after we leave" is a risk to write down, not a secret to hide.
- **Do the feasibility check before you commit to a date.** An hour here saves a month later.

## ➡ Next

[05 · Stakeholders and communication](05-stakeholders-and-communication.md): how to keep everyone aligned once the scope is signed, including how to deliver the bad news. Back to the [fde hub](README.md).
