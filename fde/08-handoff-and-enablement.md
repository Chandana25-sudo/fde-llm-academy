# 08 · Handoff and enablement

> **Time:** ~40 min  ·  **Pairs with:** [module 11 · evals](../modules/11_evals/README.md), [module 12 · production LLM](../modules/12_production_llm/README.md)  ·  **Templates:** [handoff checklist](templates/handoff-checklist.md), [runbook](templates/runbook.md), [eval plan](templates/eval-plan.md), [postmortem](templates/postmortem.md)

## 🎯 After this you can

- define "handed off" in terms a sponsor can sign: what the customer team can do without you
- plan the last three weeks of an engagement backwards from handoff day
- write docs for the person who will be on call, not for the person who built it
- run training that matches each audience instead of one demo for everyone
- review success criteria honestly, including the ones you missed
- open an expansion conversation without it sounding like a sales pitch

> [!NOTE]
> **Why it matters:** Globex's pilot works. The sponsor loves it. You are rotated to the next
> customer on Monday. On Tuesday a model-id change from the gateway team breaks the extraction job,
> and the only person who understands the retry logic is on a plane. Three weeks later the sponsor
> tells their boss "it stopped working" and the project is quietly shelved. Good handoffs are not
> politeness. They are how the value you built survives the day you leave.

---

## 1. What "handed off" means

It does **not** mean the last commit is pushed. It means the customer's people can run, debug and
change the system without you in the room. Watch the layers build from the bottom (it loops):

![What handed off actually means](assets/fde-handoff.svg)

1. **The base layer:** code, infrastructure and credentials are owned by the customer, in their accounts.
2. **A runbook and a named on-call owner**, tested by someone who did not write it.
3. **They own the eval set and dashboards**, so they can tell whether a change made things worse.
4. **Train each audience** on what they need: users, admins, and the on-call engineers.
5. **Review the success metric** with the sponsor, in their numbers, against the baseline.
6. **Last, the expansion conversation:** the next use cases, ranked by value and effort.

If a layer is missing, the structure above it will not hold. A beautiful training session on top of
a system nobody can redeploy is theatre.

## 2. The last three weeks, planned backwards

Do not start the handoff in the last week. Plan from handoff day backwards and tell the customer
the plan at the start of week one.

```mermaid
timeline
    title The last three weeks
    Three weeks out : Scope frozen, only fixes from here : Customer engineer shadows you : Access transferred
    Two weeks out : Customer drives, you watch : Runbook fire drill : Eval set handed over
    One week out : Training sessions, recorded : Success review with the sponsor : Open issues triaged
    Handoff day : Sign-off against the checklist : Expansion conversation : Named support path
```

| When | You | The customer |
|---|---|---|
| Three weeks out | stop adding features; fix, document, hand over access | a named engineer starts shadowing; reads the architecture note |
| Two weeks out | stay silent while they do deployments and run the runbook | they drive: deploy, roll back, rotate a credential |
| One week out | train, review, triage what is left | they confirm they can operate it; the sponsor reviews results |
| Handoff day | walk through the checklist line by line | they sign it, or tell you what is missing |

> "From next week I will only answer questions, not make changes. If something breaks, your team
> runs the runbook first, and I will watch how it goes. That is how we find what the runbook is
> missing, while I am still here."

## 3. The handoff checklist

Use the [handoff checklist template](templates/handoff-checklist.md). It lists *evidence*, not
intentions. "Runbook written" is an intention. "Runbook followed by Priya during the drill on
Tuesday, three edits made" is evidence.

| Area | Done means | Evidence |
|---|---|---|
| **Ownership** | customer owns repo, deployment, accounts, API credentials | access list with names; credentials rotated after your access ends |
| **Operations** | runbook tested, on-call named, alerts point to the runbook | fire-drill notes |
| **Quality** | eval set, grader and pass bar handed over; a way to re-run it | the [eval plan](templates/eval-plan.md); a run by their engineer |
| **Cost** | they know the monthly cost, what drives it, and the alert threshold | a one-page cost note with token counts |
| **Security** | review items closed or accepted in writing; data retention confirmed | the risk register |
| **Training** | each audience trained; recording and slides stored where they can find them | attendance, recording link |
| **Success** | before and after numbers reviewed with the sponsor | signed review notes |
| **Next** | open issues and expansion ideas ranked | a backlog they own |

## 4. Docs that actually get read

Write for **the engineer on call at 3 a.m. who has never met you**. Four short documents beat one
long one.

| Doc | Audience | Contains | Length |
|---|---|---|---|
| **README** | any new engineer | what it does, how to run it locally, how to run the tests and evals | one screen |
| **Architecture note** | the engineer who will change it | the diagram, data flow, where prompts live, the decisions you made and *why* | 2 pages |
| **Runbook** | on-call | symptoms, first checks, fixes, escalation ([template](templates/runbook.md)) | per-alert entries |
| **Eval guide** | whoever changes prompts | what the eval set covers, how to add cases, what the pass bar is | 1 page |

Rules that make docs survive:

- **Put them next to the code**, in the customer's repo, not in your drive.
- **Show the commands**, copy-pasteable, with expected output.
- **Record decisions with reasons.** "We use a larger model for extraction because the cheaper one
  missed 8% of totals; see the eval report." Future engineers will otherwise undo it.
- **Say what is deliberately not handled.** Your non-goals from the [scope](templates/one-page-scope.md)
  belong in the architecture note so nobody assumes they exist.

## 5. Training: one session per audience

One demo for everyone teaches no one. Match the session to what each group must *do*.

| Audience | They must be able to | Format | Proof it worked |
|---|---|---|---|
| **End users** | use it, know its limits, give feedback, know when *not* to trust it | 30 min live, hands-on, with real examples including failures | they complete a task unaided; the feedback button gets used |
| **Admins / ops** | manage access, read dashboards, handle common requests | 45 min walkthrough plus a cheat sheet | they answer "what do I do if..." scenarios |
| **Engineers** | deploy, roll back, change a prompt safely, run the evals | 90 min pairing session; they drive | they ship a small prompt change through the eval gate |

Record every session. Teach users the failure modes explicitly:

> "It is right about nine times in ten, and it is confident either way. Here are the three kinds of
> ticket where it is most often wrong. If it is a refund over $500, always read the original."

## 6. Success criteria: review them honestly

Open the [one-page scope](templates/one-page-scope.md) you signed in week one. The review is that
page, filled in.

| Criterion (from the scope) | Baseline | Target | Result | Verdict |
|---|---|---|---|---|
| Median time to first triage | 14 min | under 5 min | 4 min | met |
| Correct category (eval set of 300) | 71% (manual) | 90% | 88% | **missed by 2 points** |
| Agents who use it daily | n/a | 70% | 81% | met |

Do not hide the miss. Explain it:

> "Category accuracy is 88%, two points under target. The errors cluster in billing-versus-refund
> tickets, which the labels disagree on even between your own agents. Fixing that is a labelling
> decision for your team, not a model change. Here are the 40 examples."

A sponsor who hears the miss from you, with a cause and a next step, trusts the other numbers more.
Link results to the [eval plan](templates/eval-plan.md) so the numbers can be re-run by them.

## 7. Expansion without the sales voice

Expansion works when it is a **natural consequence of evidence**, not a pitch. Each of these comes
from something you saw during the engagement.

| What you noticed | What you say |
|---|---|
| a second team copies the output by hand | "Your returns team does the same copy-paste step. The same pattern would fit. Want me to scope it, one page, no commitment?" |
| quality is limited by messy source data | "The remaining errors come from inconsistent tagging in the source system. A cleanup there would lift accuracy more than any prompt change." |
| people ask for a related feature | "Three agents asked for draft replies. That is a different risk profile than triage, so I would like to scope it separately. Can we put it on the backlog?" |
| cost savings are visible | "At current volume the saving is about X per month. If you opened it to the night shift the same logic applies." |

Things not to do:

- **Do not expand before the success review.** Selling the next thing while the first has open
  misses damages both.
- **Do not promise capacity you do not control.** "I will build that next quarter" is only true if
  your manager agrees.
- **Do not hide behind the roadmap.** If you do not know, say "I will find out by Friday."

End the handoff meeting with a **named support path**: who they contact, what is covered, and for
how long. Even "two weeks of questions, then through the normal support channel" is a promise they
can plan around.

## 8. Learn from it: the project retro

A week after handoff, run a short blameless retro using the
[postmortem template](templates/postmortem.md) (it works for good outcomes too). Three questions:
what slowed us down, what surprised us, what would we do on day one next time? Feed the answers
into your next [discovery](04-discovery-and-scoping.md) and into
[product feedback](09-feedback-to-product.md).

---

## ✅ Checkpoint

<details>
<summary><b>1.</b> Why does the handoff plan start three weeks out, not in the last week?</summary>

Because the proof of a handoff is the customer operating the system while you watch. That takes
time: shadowing, a fire drill, fixes to the runbook, training. If it all happens in week one
of the end, the first real test happens after you have left.
</details>

<details>
<summary><b>2.</b> What is the difference between an intention and evidence on the checklist? Give an example.</summary>

An intention says it will be or has been done ("runbook written"). Evidence shows it works ("a
customer engineer followed the runbook in a drill and we made three edits"). Sign-off should be
based on evidence.
</details>

<details>
<summary><b>3.</b> A success target was missed by two points. What do you do in the review?</summary>

Report it plainly, show the cause with examples, say whether it is a model, data or definition
problem, and propose a next step with an owner. Never bury it; the sponsor will find it later and
discount everything else.
</details>

<details>
<summary><b>4.</b> Why do you train end users on failure modes, not only features?</summary>

Users who know where it is weak use it safely and report problems usefully. Users who only saw
a perfect demo either over-trust it or abandon it after the first wrong answer.
</details>

## 🧭 Field notes

- **Hand over the eval set like you hand over the code.** It is the customer's only defence
  against regressions after you are gone.
- **Rotate the credentials you used.** Your access should end on handoff day, and the checklist
  should say it did.
- **Leave a "why" trail.** Decisions without reasons get reversed within a year.
- **Ask who will own it in six months** during week one, not week twelve. A project with no owner
  cannot be handed off.
- **Say goodbye on a high note and a clear path.** You will often be back for the next use case.

## ➡ Next

[09 · Feedback to product](09-feedback-to-product.md): the lessons you collected are valuable to
people who never met your customer.
