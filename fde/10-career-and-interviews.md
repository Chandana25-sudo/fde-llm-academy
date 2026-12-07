# 10 · Career and interviews

> **Time:** ~40 min  ·  **Pairs with:** [03 · skills map](03-skills-map.md), [engagement 01](../engagements/01_support_triage/README.md), [the roleplay simulator](simulations/README.md)

## 🎯 After this you can

- describe the stages of a typical FDE interview loop and prepare for each one
- turn every module and engagement in this repo into a portfolio artifact you can safely publish
- follow a 30/60/90 day plan where each checkbox produces something you can show
- tell a project story that shows judgement, evidence and customer impact, not just code
- ask interviewers the questions that reveal whether a specific FDE role is a good one
- be honest about what you have and have not done, and still make a strong case

> [!NOTE]
> **Why it matters:** two candidates have the same Python skills. Both are asked, "Tell me about a
> time a project went off track." One describes a clever fix. The other says: "The sponsor's target
> was 90% accuracy. Our eval showed 71% a week before the deadline. I told them the same day, with
> two options and a recommendation. We narrowed the scope, hit 92% on the narrower set and shipped
> on time. They expanded it a quarter later." The second candidate has shown the actual job:
> measurement, communication, trade-offs, and trust. You can build that story from this repo.

---

## 1. What interview loops tend to test

Loops vary a lot between organisations, so treat this as a map of what is *commonly* tested, then
ask the recruiter what yours contains.

| Stage | What it tends to look like | What they are looking for | How to prepare with this repo |
|---|---|---|---|
| **Recruiter / intro** | 30 min conversation about you and the role | motivation, communication, realistic expectations of travel and ambiguity | read [01](01-what-is-an-fde.md); have a two-minute "why FDE" answer |
| **Coding** | a practical problem in Python or TypeScript: parse messy data, call an API, handle errors | clean, working code; edge cases; testing instinct | modules [01](../modules/01_python_for_ts_devs/README.md)-[06](../modules/06_data_and_sql/README.md); write tests first |
| **LLM application design** | "design an assistant for X" on a whiteboard | scope control, evals, failure modes, cost, safety, what you would *not* build | modules [07](../modules/07_claude_api_basics/README.md)-[12](../modules/12_production_llm/README.md); say how you would measure it |
| **Customer scenario** | you play an FDE on a discovery call or a status call with an interviewer as the customer | good questions, listening, saying no, restating, setting expectations | practise with [`uv run academy roleplay`](simulations/README.md); read [04](04-discovery-and-scoping.md) and [05](05-stakeholders-and-communication.md) |
| **Debugging / systems** | a broken pipeline or deployment; find the cause | method, not magic: hypothesis, evidence, narrowing | the ladder in [07](07-deploying-in-customer-environments.md) |
| **Project deep dive** | 45 min on something you built | ownership, depth, honesty about trade-offs and mistakes | your engagement write-ups (section 2) |
| **Behavioural** | stories about conflict, ambiguity, failure | judgement, humility, how you treat people | section 5 below |

```mermaid
flowchart LR
    A["Intro call"] --> B["Coding"]
    B --> C["LLM app design"]
    C --> D["Customer scenario"]
    D --> E["Project deep dive"]
    E --> F["Behavioural and team"]
    F --> G["Offer or feedback"]
    D -.->|"practise here most"| H["Roleplay simulator"]
```

> [!TIP]
> The stage most TypeScript engineers under-prepare is the **customer scenario**. Strong coders
> often jump to solutions in minute two. Practise asking questions for ten minutes first.

## 2. A portfolio plan that uses this repo

A portfolio for an FDE is not a pile of code. It is **evidence you can run a project**: a scope, an
eval, a deployed thing, a write-up. Everything below is a by-product of coursework you are doing
anyway.

| Source in this repo | Artifact to publish | What it proves |
|---|---|---|
| Modules [00](../modules/00_setup/README.md)-[06](../modules/06_data_and_sql/README.md) | a small public repo of your solved exercises and a short "Python for a TypeScript dev" notes file | you can learn a language fast |
| Modules [07](../modules/07_claude_api_basics/README.md)-[09](../modules/09_tool_use_and_agents/README.md) | a tiny CLI or script of your own (fictional data) with tests that run offline | you test LLM code |
| Module [11](../modules/11_evals/README.md) | an eval write-up: dataset, metric, results, one regression you caught | you measure quality |
| [Engagement 01](../engagements/01_support_triage/README.md) | the full set: discovery notes, [one-page scope](templates/one-page-scope.md), [eval plan](templates/eval-plan.md), a short demo recording, [runbook](templates/runbook.md), [handoff checklist](templates/handoff-checklist.md) | you ran the whole lifecycle |
| [Engagement 02](../engagements/02_invoice_extraction/README.md) | a field-level accuracy report and a "what failed and why" section | you handle messy documents honestly |
| [Engagement 03](../engagements/03_policy_qa/README.md) | a grounded Q&A demo with a refusal test and a faithfulness measure | you know how retrieval fails |
| [Roleplay simulator](simulations/README.md) | a log of three calls with your score, what you missed and what you changed | you practise deliberately |
| [Postmortem template](templates/postmortem.md) | one blameless write-up of a mistake you made during the engagements | you learn in public |

### Publish safely

- **Fictional data only.** Use the data and companies provided in the engagements, or invent
  your own. Never paste real customer, employer or colleague material, even "anonymised".
- **No secrets, ever.** Check for keys in code, notebooks, `.env` files and screenshots before you
  push. If one slips out, rotate it immediately.
- **No employer material.** Do not publish anything from your day job without written permission.
- **Say what is fictional.** A line at the top: "All customers and data here are invented for
  training."
- **Keep the write-up short.** One page per engagement: problem, approach, results with numbers,
  what failed, what you would do next.

> [!IMPORTANT]
> A write-up that admits a miss ("88% against a 90% target, here is why") reads as more credible
> than one that claims everything worked. Interviewers have shipped real projects too.

## 3. A 30/60/90 day plan

Work at your own speed; the point is that each block ends with something you can show. Watch the
plan (it loops):

![A 30, 60 and 90 day plan](assets/fde-learning-plan.svg)

1. **Days 1-30:** Python fluency, the Claude API and prompting, the role itself, and your first three roleplays.
2. **Days 31-60:** tools, retrieval and evals, then engagement 01 end to end with a recorded demo.
3. **Days 61-90:** production skills, two more engagements, and rehearsing your stories out loud.

| Window | Do | Show |
|---|---|---|
| Days 1-30 | modules 00-08; read fde/[01](01-what-is-an-fde.md) to [04](04-discovery-and-scoping.md); three roleplays; self-assess with the [skills map](03-skills-map.md) | solved exercises repo; skills self-assessment; roleplay log |
| Days 31-60 | modules 09-11; engagement 01; write the scope before you build; record a 3-minute demo | the engagement 01 write-up; the demo recording; the eval report |
| Days 61-90 | modules 12-14; engagements 02 and 03; one postmortem; five mock interviews | two more write-ups; a postmortem; a one-page "how I work" note |

Re-run the self-assessment at day 30, 60 and 90. Watching the numbers move is motivating, and the
gaps tell you what to study next.

## 4. Talking about the work

FDE interviewers listen for four things in every story: **a customer outcome, a decision under
uncertainty, evidence, and what you learned.** Adapt STAR (Situation, Task, Action, Result) to
add two letters: **E**vidence and **L**earning.

| Part | Ask yourself | Length |
|---|---|---|
| **S**ituation | who was the customer, what hurt, what was the constraint? | 2 sentences |
| **T**ask | what exactly was *yours* to deliver? | 1 sentence |
| **A**ction | what did you decide, and what did you reject? (Name alternatives.) | the longest part |
| **R**esult | a number, or an honest "unknown, and why" | 1-2 sentences |
| **E**vidence | how do you know? An eval, a before/after, a quote | 1 sentence |
| **L**earning | what would you do differently? | 1 sentence |

**A worked example** (based on a fictional engagement, with numbers you would replace by your own
measured results):

> **S:** "Acme's support team handled about 4,000 tickets a day, and triage took agents a median
> of 14 minutes. The sponsor wanted it under five, but the data included personal details and the
> security team had not approved sending it anywhere."
>
> **T:** "I was the engineer on the engagement: discovery through handoff."
>
> **A:** "I started by asking agents to walk me through ten real tickets, which showed that the
> real delay was agents copying data between three tools, not classification. I wrote a one-page
> scope with a measurable target and two non-goals: no auto-sending replies and no refunds. I
> proposed redacting personal details before the model saw them, and rejected a free-text
> approach in favour of structured output with a fixed category list so we could measure it. I
> built the thinnest slice first, then built a 300-ticket eval set labelled by two agents."
>
> **R:** "Median triage time dropped from 14 to 4 minutes in the pilot, and category accuracy was
> 88% against a 90% target."
>
> **E:** "Both numbers came from the eval set and the pilot logs. I reported the two-point miss to
> the sponsor with the 40 examples, and the errors clustered in billing versus refund tickets
> where the agents themselves disagreed."
>
> **L:** "I would have asked for the labelling disagreements in discovery. It would have changed
> what we promised."

Stories to prepare (one each, written as above):

1. a project that was going off track, and how you told someone
2. a time you said no to a request, and what you offered instead
3. a technical failure you debugged to root cause
4. a time you learned a new domain quickly
5. a disagreement with a stakeholder or colleague
6. a mistake that cost something, and what changed

Practise **out loud**, timed at two minutes. A story that reads well but cannot be spoken is not
ready.

## 5. Questions to ask them

You are interviewing the role too. FDE jobs vary from "embedded engineer with real ownership" to
"on-site support with a better title".

| Ask | What a good answer sounds like |
|---|---|
| "What does a typical engagement look like, start to finish?" | a lifecycle like [02](02-the-engagement-lifecycle.md), with measurement and a handoff |
| "How much of the time is customer-facing, and how much travel?" | a specific number or range, honestly given |
| "Who decides what we build: the customer, the FDE, or product?" | a clear answer, with a way to say no |
| "How does field feedback reach the product team?" | a real channel and examples that changed something |
| "What happened on the last engagement that went badly?" | a candid story and a lesson |
| "How are FDEs measured and promoted?" | customer outcomes and impact, not hours billed |
| "What does support after handoff look like?" | a defined path, not "you will be paged" |

## 6. Honest advice

- **The first year is uncomfortable.** You will be asked questions outside your expertise by
  people who assume you know. "I do not know yet, I will find out by Friday" is a complete sentence.
- **Breadth beats depth at the start,** then depth where you are repeatedly useful. Do not wait to
  master everything before applying.
- **Do not claim what you have not done.** Say "I built it in a course environment with fictional
  data" and then show the work. Interviewers ask follow-ups until they reach the edge of your
  knowledge, so being exact about that edge is safer than bluffing.
- **Communication is half the job.** If writing and speaking feel like the weak side, practise them
  as deliberately as code. The [communication guide](05-stakeholders-and-communication.md) has the
  exercises.
- **Look after yourself.** Travel, context switching and ambiguity are real
  ([01](01-what-is-an-fde.md) is honest about this). Choose a role whose pace you can sustain.

---

## ✅ Checkpoint

<details>
<summary><b>1.</b> Which interview stage do strong coders most often under-prepare, and how do you practise it with this repo?</summary>

The customer scenario. Practise with `uv run academy roleplay` (the personas in
[`simulations/`](simulations/README.md)), spend the first ten minutes only asking questions, and
check your debrief for the facts you missed.
</details>

<details>
<summary><b>2.</b> Why should a portfolio write-up admit a missed target?</summary>

Because it shows the measurement is real and that you report honestly. A write-up in which
everything worked looks untested. A miss with a cause and a next step shows judgement.
</details>

<details>
<summary><b>3.</b> Which two letters do we add to STAR, and why?</summary>

Evidence and Learning. Evidence shows you measured instead of guessed. Learning shows you improve
and are honest about mistakes. Both matter in a role where you operate with little supervision.
</details>

<details>
<summary><b>4.</b> You have only used the course's fictional data. How do you describe that in an interview?</summary>

State it plainly: "This was a training engagement with invented customers and data, run end to
end with a scope, an eval and a handoff." Then talk about the decisions and numbers. Being exact
builds more trust than implying production experience.
</details>

## 🧭 Field notes

- **Record yourself** answering two stories. Watching it back is uncomfortable and the fastest
  way to improve.
- **Keep a "brag and blunder" log** as you work through the course: wins and mistakes, with dates
  and numbers. It becomes your story bank.
- **Do a mock customer call with a friend** who plays difficult. Ask them to hold back one
  important fact, as the simulator does.
- **Follow up with value.** After an interview, send a short note that includes one thing you
  thought of afterwards. It shows the same habit the job needs.
- **Do not wait to feel ready.** Apply when you can show one complete engagement, even a fictional one.

## ➡ Next

Back to the [FDE hub](README.md) to review the whole map, or start a roleplay with
`uv run academy roleplay` and use the [simulator guide](simulations/README.md).
