# 05 · Stakeholders and communication

> **Time:** ~45 min · **Pairs with:** [04 · Discovery and scoping](04-discovery-and-scoping.md), [module 11 · Evals](../modules/11_evals/README.md), the [status-update](templates/status-update.md) and [demo-script](templates/demo-script.md) templates
>
> 🎬 One animated diagram loops below. No code in this doc: the skill here is words.

## 🎯 After this you can

- tell the same fact to an executive, an engineer and an end user, each in the form they can act on
- explain LLM errors and variation to a non-technical sponsor in one honest paragraph
- run a demo that builds trust, including a failure you planned on purpose
- deliver bad news early, in writing, with evidence, options and a recommendation
- write a weekly status update a sponsor reads in 30 seconds
- say no to a request without saying the word "no"
- name who decides what with a DACI, and keep a decision log

> [!NOTE]
> **Why it matters:** week 6 of an engagement, Thursday 4:40 p.m. Your eval says routing accuracy fell from 78% to 71% after a data refresh. On Friday at 9 a.m. the sponsor presents progress to her VP. You can tell her today, with a cause and two options. Or she can find out on stage from an agent who says "it's been weird lately". Both are survivable. Only one keeps her trust, and the fix is the same either way.

---

## 1. Same fact, different audiences

You will have five or six audiences in one project. They do not want less truth; they want a different *shape* of it.

| Audience | Cares about | Wants from you | Avoid |
|---|---|---|---|
| **Executive sponsor** | outcome, date, risk, money | status colour, one number, a decision to make | architecture, model names, jargon |
| **Business owner** (ops or support lead) | their team's day, their metrics | "what changes Monday", training plan | "it's just a prompt problem" |
| **End users** | will this make my job harder? | honest limits, how to override it | hype ("AI will do the work") |
| **Customer engineers** | will I be paged for this? | diagrams, logs, runbook, how to change it | hand-waving about "the model" |
| **Security and compliance** | data flow, access, evidence | exact answers, owners, a paper trail | guessing, "it should be fine" |
| **Procurement or project manager** | scope, dates, change control | the written scope and the change process | surprise extras |

The same fact, three ways:

```mermaid
flowchart TD
    F["Fact: routing accuracy is 71%, target 85%"]
    F --> X["Executive"]
    F --> E["Engineer"]
    F --> U["End user"]
    X --> X1["Pilot slips one week unless we agree to narrow scope. Decision needed Friday."]
    E --> E1["Refund vs billing confusion after the data refresh. 60 new labelled examples added, rerun tonight."]
    U --> U1["It will sometimes suggest the wrong queue. Change it with one click. Tell us which ones it got wrong."]
```

**The test for any message:** can the reader tell, in one sentence, what you need from them (if anything) and by when?

## 2. Setting expectations: variation and errors

Software people expect the same input to give the same output. A language model can give different wording on different runs, and sometimes a confident wrong answer. If you do not say this *before* the first demo, the first wrong answer becomes a crisis. If you say it early, it becomes a design topic.

Say it in three moves, early and often:

1. **Name it.** "This system will be wrong some of the time. Our job is to measure how often, and make the wrong answers cheap."
2. **Quantify it.** "On 200 real tickets, it picked the same queue as your senior agents 78% of the time. Tier 2 agents agree with *each other* about 90% of the time. So 90 is the realistic ceiling."
3. **Design for it.** "An agent approves every suggestion, and every suggestion shows the sentence it was based on."

Here is how you say it to a sponsor in one breath:

> "Think of it as a fast new hire: usually right, occasionally confident and wrong. We cannot promise it is never wrong. We can measure how often, put a human where mistakes are expensive, and watch the number every week."

Words that help, words that hurt:

| Instead of | Say |
|---|---|
| "It's 95% accurate." | "On 200 tickets labelled by your team last quarter, it matched 95% of the time. On the hardest 20, 11 of 20." |
| "The AI hallucinated." | "It stated something the source text does not say. Here is how we catch that: every answer shows its source." |
| "It should be deterministic." | "Wording will vary. The *decision* (which queue) should be stable, and we test that." |
| "We'll fix it in the next version." | "Here is what I will try, how I will know it worked, and by when." |
| "It works." | "It meets the bar we agreed: 85% on the test set." |

> [!TIP]
> Do not promise identical outputs. Current Claude models do not even let you set sampling parameters such as temperature (see [module 07](../modules/07_claude_api_basics/README.md)). You get stability from clear prompts, structured output, and an eval that tells you when behaviour moves ([module 11](../modules/11_evals/README.md)).

## 3. Demos that build trust

A demo is not a performance. It is evidence. People trust a system that shows its limits more than one that has none.

The shape of a demo that works:

1. **Open with their number.** "Today a ticket waits nine hours for a first reply."
2. **Use their data**, picked by them if possible. "Last Tuesday's tickets. I did not choose them."
3. **Show the source.** Every answer displays the text it is based on.
4. **Plan a failure.** Pick a hard case, show the system getting it wrong, and show how the human catches it.
5. **Show the numbers**: eval table, cost per ticket, latency. Not adjectives.
6. **End with an ask.** "Ten agents, two weeks, here is what we will measure."

```mermaid
flowchart LR
    A["Their number"] --> B["Golden path<br/>one real ticket"]
    B --> C["Two more<br/>from their data"]
    C --> D["Planned failure<br/>and how it is caught"]
    D --> E["Eval table<br/>and cost"]
    E --> F["One clear ask"]
```

Use the [demo-script template](templates/demo-script.md): it has the run of show, the pre-flight list and a table of "if it goes wrong" responses.

**When the model says something strange live**, do not apologise or hide it:

> "Good catch. That is the kind of thing the approval step is for. Let me show you what the agent would see."

**When you do not know:** "I don't know yet. I'll find out and send it by tomorrow noon." Then write it down in front of them and do it.

## 4. Delivering bad news

Bad news is normal in LLM work. Prompts regress, data is worse than promised, targets turn out to be unrealistic. What the customer remembers is *how* you told them.

![Delivering bad news without losing trust](assets/fde-bad-news.svg)

1. You find the problem on your own eval, before anyone else does. That is the system working.
2. Tell the sponsor the same day, in writing. Never wait for the weekly call.
3. Bring what you know: the likely cause, the evidence, and options with cost and risk.
4. Give a recommendation, not a menu. Say which option you would pick and why.
5. The sponsor decides. Your job was to make the decision easy and informed.
6. Confirm the decision and the new date in writing the same day.

Here is how that first message reads:

> **Subject:** Heads-up: accuracy dipped to 71% (target 85%). Plan inside.
>
> Hi `<sponsor>`, our weekly eval run this afternoon shows routing accuracy at 71%, down from 78%. The likely cause is the data refresh on Monday: refund and billing tickets now overlap. I have confirmed it on 40 failing cases (attached).
>
> Options: **A** merge the two categories (back to about 80% quickly, simpler for agents); **B** add 60 labelled examples (probably reaches 85%, adds about 4 days). I recommend **A** now and **B** in parallel.
>
> I need a decision by Friday 10 a.m. so it does not affect the pilot date. Happy to talk it through today.

What to avoid:

| Mistake | Why it hurts |
|---|---|
| Waiting for the "right moment" | The moment never comes; it just gets later |
| Blaming the customer's data, the model or a teammate | Even if true, it sounds like excuses. State the cause neutrally |
| Burying the news in paragraph four | The sponsor stops reading at the first good sentence |
| Offering only problems | Without options you hand over the work |
| Over-apologising | Calm, factual and specific beats dramatic |

## 5. Written status updates

Spoken updates vanish; written ones are your memory and your cover. Send one every week, same day, same channel. The full format is in the [status-update template](templates/status-update.md). The rules:

- **Lead with the colour and one sentence.** The first line is the whole message for most readers.
- **Be honest with colours.** GREEN means on track against the *scope page*. AMBER means a plan is needed. RED means a decision is needed from the reader.
- **One metric table.** Last week, this week, target.
- **Every blocker has an owner and a date**, or it is just a complaint.
- **At most one decision per update**, put near the top.
- **200 words.** If you need more, link to a page.

An example subject line for each colour:

| Colour | Subject line |
|---|---|
| GREEN | "Triage copilot, week 4: GREEN. Accuracy 74% (target 85%), on plan" |
| AMBER | "Triage copilot, week 5: AMBER. Sandbox access delay may slip pilot a week" |
| RED | "Triage copilot, week 6: RED. Decision needed: narrow scope or move date" |

## 6. Saying no (and "not yet")

Customers ask for more because they are excited, not because they are rude. A good no protects the project and the relationship.

```mermaid
flowchart LR
    A["Acknowledge<br/>the goal"] --> B["Name the<br/>trade-off"]
    B --> C["Offer an<br/>alternative"]
    C --> D["Ask them<br/>to choose"]
```

Here is how you say no to a scope request:

> "I can see why you want that, because it would save your team another hour a day. Adding it before the pilot would move the date by about three weeks and put the accuracy target at risk. Two options: we put it on the Friday list and start it right after handoff, or we swap it for something already in scope. Which would you rather?"

More real examples:

| They ask | You say |
|---|---|
| "Can you guarantee 99% accuracy?" | "I can't guarantee a number before we have measured one. Let's agree the bar on your own data this week, and I will tell you exactly where we are every Friday." |
| "Skip the eval, we're in a hurry." | "The eval is what lets me say it works. A smaller set is fine: 100 tickets is two days. Without it, neither of us knows if Friday's change made it worse." |
| "Let it send replies automatically." | "That is a great v2 and it needs its own test and an approval path. For now every reply is approved by an agent. Can we agree the criteria to switch it on after the pilot?" |
| "Give it write access to production." | "Let's start read-only and have it propose changes. Once the proposals have been right for two weeks, we can discuss writes with your security lead." |
| "Can you just put the real data in the demo?" | "I'd rather not until your security team has signed off the data flow. I can use redacted tickets today and show the real ones after approval." |
| "Can we launch next week?" | "We can launch a pilot with 5 agents next week. Full launch needs the rollback test and training, so the earliest honest date is the 24th." |

A **no** is firm. A **not yet** has a condition and a date. Prefer "not yet, and here is what would change my answer".

## 7. Decisions: who decides, and how to write it down (DACI)

Half of the projects that stall are not blocked by a hard problem but by an unmade decision: nobody knows who may decide, so nobody does. **DACI** is a lightweight way to fix that. For any decision that matters (the success bar, whether to launch, which data may be used), name four roles:

| Role | Meaning | Example: "Do we launch the pilot on the 24th?" |
|---|---|---|
| **D**river | runs the process, gathers input, drives to a decision | you (the FDE) |
| **A**pprover | makes the final call; exactly one person | the sponsor |
| **C**ontributors | give input before the call; are consulted | security lead, integration engineer, team lead |
| **I**nformed | told after the decision | the wider support team, your manager |

Two rules make it work: **exactly one Approver**, and the decision is **written down** with its date and reason. A decision log of five lines per entry in your [status updates](templates/status-update.md) prevents most "I thought we agreed..." conversations in week 8.

```mermaid
flowchart LR
    Q["Decision needed"] --> D["Driver frames it<br/>options and recommendation"]
    D --> C["Contributors react<br/>by a deadline"]
    C --> A{"Approver decides"}
    A --> L["Write it in the log"]
    L --> I["Tell the Informed"]
```

## 8. Patterns you will meet

| Person | What is going on | What helps |
|---|---|---|
| The skeptical engineer ("it's just autocomplete") | They have seen hype fail, and they will carry the pager | Show the eval and the failure handling. Ask what they would test. Make them a reviewer |
| The executive who wants magic | They saw a demo elsewhere | Anchor on the metric and the date. Show a smaller win quickly |
| The over-selling champion | Their enthusiasm is risk if expectations run ahead of the evidence | Put limits in writing in the user guide, with their name on it |
| The silent stakeholder | No news is not good news | Ask directly: "What would make you nervous about this?" |
| The reviewer who is always "too busy" | Review time is your critical path | Book time in their calendar early; send small, specific asks |

## ✅ Checkpoint

<details>
<summary><b>1.</b> A sponsor asks, "Is it accurate?" What do you say instead of a percentage?</summary>

Give the percentage with its context: the test set (how many, from where, labelled by whom), the bar you agreed, and the hardest cases. For example, "78% on 200 tickets labelled by your Tier 2 team; the bar is 85%; it struggles with refund versus billing." A bare number sounds like a promise.
</details>

<details>
<summary><b>2.</b> Your eval drops 7 points on Thursday and the sponsor presents on Friday. What do you send, and when?</summary>

Today, in writing: the number, the likely cause with evidence, two or three options with cost and risk, your recommendation, and the decision date. Then follow up by call. The same-day heads-up is the point; the sponsor should never learn from someone else.
</details>

<details>
<summary><b>3.</b> What makes a demo build trust instead of just impressing?</summary>

Their data, shown sources, numbers, and a planned failure with the human catching it. It ends with a specific ask. A demo that never fails makes people wonder what you are hiding.
</details>

<details>
<summary><b>4.</b> Write a "not yet" for "Let it send emails to customers automatically."</summary>

For example: "That is a good next step. For the pilot every reply is approved by an agent, so we can measure how often a draft is wrong. If the approve-unchanged rate stays above 95% for a month, let's design an auto-send path together, with a daily cap and a kill switch." It names the condition and the next step.
</details>

## 🧭 Field notes

- **Write the number before the story.** Most arguments about "does it work" are arguments about an unwritten bar. Agree it in the [one-page scope](templates/one-page-scope.md).
- **No surprises is the whole job.** If the sponsor hears something for the first time in a meeting, you were late.
- **Keep a "questions owed" list** in every meeting. Closing it within a day builds more trust than any slide.
- **Recap in writing after every call**, three bullets: decisions, actions with owners and dates, open questions.
- **Praise in public, correct in private**, especially when the customer's own engineers are in the channel.

## ➡ Next

[06 · Security, privacy and compliance](06-security-privacy-compliance.md): the questions every enterprise customer asks before you get production access, and how to be the FDE who has the answers ready.
