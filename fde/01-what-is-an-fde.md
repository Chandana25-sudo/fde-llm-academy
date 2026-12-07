# 01 · What is a Forward Deployed Engineer?

> **Time:** ~45 min · **Pairs with:** [02 · Lifecycle](02-the-engagement-lifecycle.md), [03 · Skills map](03-skills-map.md) · **Code needed:** none
>
> 🎬 One animated diagram loops below. Everything here is written to be honest, including the parts that are not glamorous.

## 🎯 After this you can

- describe the FDE job to a friend in two sentences, and to a hiring manager in two minutes
- say how an FDE differs from a software engineer, a solutions or sales engineer, a consultant, a support engineer and a product manager
- describe a realistic week, including the unglamorous Thursday
- say what a good first 30, 60 and 90 days look like
- name the real downsides, and decide whether they are acceptable to *you*

> [!NOTE]
> **Why it matters:** on day one of a project, the customer's VP says "so what do you do here, exactly?" If your answer is "I write code", you will be treated like a contractor. If it is "I make sure this project reaches the outcome you care about, and I build whatever that takes", you will be treated like a partner. The role is defined by *ownership of an outcome in someone else's environment*, and that changes how you work every day.

---

## 1. The role in one paragraph

A Forward Deployed Engineer is a software engineer who works **at the customer's edge**: embedded with a customer's team (on site, remote, or both) to take a real business problem, build a working solution for it with the product's technology, get it running in the customer's environment, and leave the customer able to run it. The name comes from the idea of *deploying forward*, toward the customer, instead of waiting for requirements to arrive over a wall.

For LLM work, an FDE is the person who answers: *"Can this actually work for us, with our messy data and our rules, and how will we know?"* and then makes the honest answer a running system.

```mermaid
flowchart LR
    C["Customer<br/>problem, data, people, rules"]
    F["FDE<br/>embedded, owns the outcome"]
    P["Product and engineering<br/>platform, roadmap"]
    C -->|"context, access, feedback"| F
    F -->|"working solution, evals, training"| C
    F -->|"bugs, gaps, evidence"| P
    P -->|"fixes, features, guidance"| F
```

The FDE sits on the line between the two. That is why the job is both a technical one and a relationship one.

## 2. What you actually do

Responsibilities, with a rough share of a typical build-phase week (these vary a lot by employer and by phase):

| Responsibility | What it looks like | Share |
|---|---|---|
| **Discover** | calls, shadowing users, reading their data, finding the real problem | 15% |
| **Scope** | one-page scope, success metric, non-goals, risks | 10% |
| **Build** | prompts, tools, retrieval, glue code, data cleaning, integrations | 30% |
| **Evaluate** | build the test set, run it, read failures, decide what to fix | 15% |
| **Deploy** | access, secrets, networking, security answers, rollout, runbook | 10% |
| **Communicate** | status updates, demos, expectation-setting, bad news | 10% |
| **Hand off and enable** | docs, training, on-call setup, expansion conversations | 5% |
| **Feed back to product** | good bug reports, evidence-backed requests, patterns | 5% |

The three that surprise people: **evaluation** is a big, ongoing share (module [11](../modules/11_evals/README.md)); **deploy** is rarely just "push to a server"; and **communicate** is real work, not overhead.

> [!TIP]
> If you want a one-line job description: **"turn an unclear business problem into a measured, deployed, handed-over system."**

## 3. How it differs from the roles next door

Roles blur at the edges, and companies use titles differently. This table describes the *tendencies*, so you can recognise the shape of a job description.

| | Software engineer | Solutions / sales engineer | Consultant | Support engineer | Product manager | **FDE** |
|---|---|---|---|---|---|---|
| **Main goal** | ship product features for many users | help win a deal; show it can work | advise and deliver a recommendation or a project | resolve customer problems with the existing product | decide what the product should do | make one customer's problem work in production |
| **Writes production code?** | yes, in the product | demo-grade, rarely | sometimes, often throwaway | scripts and fixes | no | yes, in the customer's context |
| **Customer contact** | little | high, before the sale | high, project-long | high, ticket by ticket | medium, research | very high, project-long |
| **Time horizon** | quarters | days to weeks | weeks to months | hours to days | quarters to years | weeks to months |
| **Success is** | the product works and scales | the deal closes | the client is satisfied with the work | the ticket is solved, the customer is not annoyed | the product wins in the market | the customer's metric moved and they can run it |
| **What they might say** | "that is a customer-specific hack" | "the demo is ready" | "that is out of scope for this phase" | "that is documented here" | "that is on the roadmap" | "let us measure it on your data" |
| **Typical blind spot** | ignores the messy edge | overpromises | leaves before it runs | treats symptoms | too far from the customer | builds too much custom code |

A few honest distinctions:

- **vs software engineer.** You build for *one* customer's context, and you stop when it works there; you do not own the product. But you own the outcome end to end, including the parts that are not code.
- **vs sales engineer.** The deal is signed; you build the real thing. You are accountable for it still working in month three, not for the demo.
- **vs consultant.** You write and deploy code, and your deliverable is a running system and an eval, not a slide deck. You also report to a product company, so you have a stake in the product getting better.
- **vs support engineer.** You are proactive and project-shaped, not reactive and ticket-shaped. But the best FDEs learn a lot from support.
- **vs product manager.** You do not decide the roadmap. You are its best source of evidence ([guide 09](09-feedback-to-product.md)).

## 4. A week in the life

A realistic build-phase week. Not every day is on site; not every FDE works this way.

![A week in the life of an FDE](assets/fde-week-in-life.svg)

1. **Monday:** agree priorities with the sponsor, then read real failures (not the summary) before touching code.
2. **Tuesday:** heads-down. Change one thing, run the eval, keep the change only if it helps.
3. **Wednesday:** on site. Sit next to the people who will use the system. The best bugs are found here.
4. **Thursday:** the unglamorous day: security questions, an access ticket, a network call.
5. **Friday:** a written status update, notes for whoever takes over, and a product bug filed.

And a single day, to make it concrete. A Wednesday on site in week 4 of the support-triage engagement:

| Time | What happens | Why it matters |
|---|---|---|
| 08:30 | Coffee with Tomás, who owns the helpdesk integration. He mentions the webhook retries three times, then gives up. | You now know a ticket can be dropped silently. Added to the risk register. |
| 09:15 | Sit with a tier-1 agent for an hour and watch her work. She re-types the same refund reply 12 times. | The drafting feature is not a nice-to-have; it is the whole point. |
| 10:30 | Re-run the eval on her 30 "weird" tickets. Accuracy on security tickets: 6 of 9. | You will not ship auto-routing for that category. Human review stays. |
| 12:00 | Lunch. A manager mentions in passing that a competitor product is being trialled. | A deadline you did not know about. You tell your own manager that afternoon. |
| 13:30 | Demo to the support team. The planned failure goes wrong in the way you rehearsed. Trust goes up. | See [05 · demos](05-stakeholders-and-communication.md#3-demos-that-build-trust). |
| 15:30 | 30 minutes with the security contact: where does the ticket text go, and what do we log? | You will need a one-page data-flow diagram by Friday. |
| 17:00 | Write the status update while it is fresh. File a bug about a response-format quirk. | Written down the same day, or it is lost. |

## 5. What success looks like: the first 30, 60, 90 days

Success in the *role* (a new job), not on a project. Your employer will have its own plan; treat this as a sanity check.

```mermaid
timeline
    title First 90 days as an FDE
    Days 1-30 : Learn the product deeply : Ship a small thing with a mentor : Sit in on three customer calls : Write your first status update
    Days 31-60 : Run discovery on a small engagement : Write a one-page scope that is signed : Build and eval a thin slice : File two good product reports
    Days 61-90 : Own a customer relationship : Demo to the customer with a planned failure : Pass a security review : Draft the handoff plan
```

| Window | You are good if | Warning signs |
|---|---|---|
| **Days 1-30: learn** | you can explain the product's strengths and limits without notes; you have shadowed calls; you shipped one small, real thing; people know your name | you are building in isolation; you have not spoken to a customer; you avoid asking basic questions |
| **Days 31-60: do with a net** | you ran part of a discovery call; your scope was signed without major rewrites; you ran an eval and could explain its limits; you wrote status updates people actually read | scopes keep growing; you promise numbers you have not measured; your demos only show the happy path |
| **Days 61-90: own it** | one customer trusts you to run their project; you hear "can you join this call?" from the sales team; your handoff plan exists before the last week; you have a pattern to share with product | you are the single point of failure; you are drowning in two customers' urgent asks; your manager learns about problems from the customer |

> [!IMPORTANT]
> **The single best predictor of a good first 90 days is writing things down.** Scope, decisions, risks, status. When something goes wrong in week 8, the person with the paper trail is calm.

## 6. The honest downsides

This job is not for everyone. Here are the real costs, so you can decide with open eyes.

| Downside | What it feels like | What helps |
|---|---|---|
| **Travel and presence** | Depends hugely on the employer: some weeks on site, some fully remote. On-site weeks mean hotels, airports and living out of a bag. | Ask in the interview for the real numbers: nights on the road per month, how it is planned, what is reimbursed. |
| **Ambiguity** | Nobody hands you a ticket. The problem is fuzzy, the data is dirty, and the customer's priorities shift. | A written scope, a risk register, and a habit of saying back what you heard. |
| **Context switching** | Customer A's urgent bug, then customer B's demo, then the security questionnaire for C. | Time-block deep work; keep one doc per customer; protect one half-day a week. |
| **You are the face of failure** | When the model gets something wrong in front of an executive, you are the person in the room, not the researcher who trained it. | Set expectations early ([05](05-stakeholders-and-communication.md)); measure; never hide an error. |
| **Product gaps become your problem** | The thing the customer needs does not exist yet and you have to work around it. | Good bug reports and workarounds ([09](09-feedback-to-product.md)); a manager who fights for you. |
| **Hero culture** | It is easy to be the person who "just fixes it" and becomes the single point of failure. | Handoff discipline ([08](08-handoff-and-enablement.md)): make yourself unnecessary on purpose. |
| **Career path ambiguity** | At some companies the ladder for FDEs is less clear than for engineers. | Ask who the senior FDEs report to and what they did next. |
| **Emotional load** | You absorb a customer's stress, deadlines and politics. | Peers who do the same job; a rule about evenings; saying no ([05](05-stakeholders-and-communication.md#6-saying-no-and-not-yet)). |

Not a downside for everyone, but worth saying: you will often be **the most technical person in a non-technical room**, and **the least senior person in a seniority-heavy one**, sometimes in the same hour.

## 7. Is this for you? A quick check

Answer honestly. Three or more "yes" in each column is a good sign.

| You will probably enjoy it if you | You will probably struggle if you |
|---|---|
| like talking to the person who has the problem | want to be left alone with a well-defined ticket for days |
| get energy from a demo that makes someone say "oh!" | find unscripted conversations draining |
| are comfortable saying "I do not know yet, I will find out" | need to be the expert in the room |
| can write a clear status update after a messy day | dislike writing |
| like shipping something smaller that works over something grander that does not | want deep research on one technical problem for months |
| can disagree politely with a senior person, in writing | avoid conflict, even healthy conflict |

If it is mixed, that is normal. Pick the weaker column and use this course to practise it: [03 · Skills map](03-skills-map.md) has a self-assessment, and the [simulator](simulations/README.md) lets you practise the call part safely.

## ✅ Checkpoint

<details>
<summary><b>1.</b> A friend asks: "So are you a consultant who codes?" What is the difference in one sentence?</summary>

An FDE's deliverable is a **running system in the customer's environment plus the evidence it works**, and they belong to a product company whose product they feed back into. A consultant's deliverable is usually advice or a project for the client, with no ongoing stake in a product.
</details>

<details>
<summary><b>2.</b> Name three things in an FDE's week that have nothing to do with writing code, and why each matters.</summary>

Examples: reading failure cases (it tells you what to fix next), written status updates (it keeps trust and creates a paper trail), security answers (a deployment is blocked without them), sitting with users (the best bugs live there), filing product bugs (it improves the platform for every customer).
</details>

<details>
<summary><b>3.</b> It is day 50. Your scope keeps growing and your demos only show the happy path. Which of the 30/60/90 warning signs is this, and what is one corrective step each?</summary>

Both are "days 31-60" warning signs. For the scope, bring back the written non-goals and run changes through a change request ([04](04-discovery-and-scoping.md)). For the demos, add a planned failure case and show the eval number, not just the best output ([05](05-stakeholders-and-communication.md)).
</details>

<details>
<summary><b>4.</b> Why is "hero culture" an FDE-specific risk?</summary>

Because FDEs are embedded and responsive, they are tempted to fix everything themselves. That makes the customer dependent on one person. The project is not done until the customer's team can run it without you; handoff is a deliverable, not an afterthought ([08](08-handoff-and-enablement.md)).
</details>

## 🧭 Field notes

- **Ask what the title means at *that* company.** Two employers with the same title can mean very different jobs. Ask about the split of build, deploy and advise, the travel, and who owns the customer relationship.
- **Own the outcome, not the code.** If a deletion of three hundred lines gets the customer to their metric faster, delete them.
- **Be the calm one.** A customer reads your face when the demo fails. Smile, say what you see, say what you will do.
- **Write things down.** Always.
- **Build a small, boring system that works before a clever one that might.**

## ➡ Next

[02 · The engagement lifecycle](02-the-engagement-lifecycle.md): the seven phases, what you produce at each, and how engagements go wrong. Back to the [fde hub](README.md).
