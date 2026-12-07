# Acme Support: ticket triage

> **Customer:** Acme Support (fictional) · **You meet:** Dana Okafor, Director of Support Operations · **Difficulty:** friendly · **Pairs with:** [engagement 01](../../engagements/01_support_triage/README.md)

Run it: `uv run academy roleplay acme-support` (type `/help` during the call). Read **only the Briefing** before your call. Everything after the spoiler line is the customer's hidden knowledge and the scoring rubric.

## Briefing

You are the Forward Deployed Engineer. Acme Support is the support organisation behind a workflow-software product. Dana sent you a kickoff email (it is section A1 of [engagement 01](../../engagements/01_support_triage/README.md)). This is the follow-up call: 30 minutes to understand the problem well enough to write a one-page scope.

- **Who you are talking to:** Dana Okafor, Director of Support Operations. Friendly, hurried, speaks in queue-and-SLA jargon, loves a number when she has one.
- **What you know:** the email says what she wants: tags, priorities, a drafted reply, an agent who always presses send. It does not say how the team works today, how good the data is, or who else must say yes.
- **Your goal:** leave able to write a one-page scope: the workflow, the data, the users, a measurable success metric, the risks, the constraints and the existing systems. Use [the question bank](../04-discovery-and-scoping.md#4-the-question-bank) if you want a checklist.
- **How to behave:** open questions beat yes/no questions. Ask for a real example. Say things back. Do not promise numbers.

```mermaid
flowchart LR
    D["Dana<br/>sponsor and owner"] --> T1["Tier-1 agents<br/>do the triage"]
    D --> SEC["Security<br/>signs off on data use"]
    D --> ENG["Integration engineer<br/>owns the helpdesk link"]
    D --> YOU["You<br/>the FDE"]
```

## Spoilers below this line

Stop here if you have not done the call yet. The next sections are what the customer knows and how you are scored.

## Persona card

- **id:** acme-support
- **customer:** Acme Support
- **speaker:** Dana Okafor
- **role:** Director of Support Operations
- **style:** friendly and hurried; talks in queues, SLAs and ticket categories; gives concrete numbers only when asked a specific question; a bit vague when the word AI comes up; answers in one to four plain sentences.

## Opening

> "Thanks for taking this on. You have my email, so you know the short version: triage is eating my team's day, and our Q1 spike is coming. Where do you want to start?"

## The business problem

Acme Support handles about 18,000 tickets a month across email, chat and a web form. Agents read every ticket, tag it by hand, decide who should see it, and often re-type the same help-centre answer. Dana wants a copilot that tags and prioritises tickets and drafts a reply for an agent to edit and send. She has thought about what she wants, but not about the data, the risks or how success would be measured. She will happily explain how things work today, and she will answer anything you ask specifically.

## Hidden facts

### F1 · Volume, channels and peaks
- **Points:** 8
- **Keywords:** volume, per month, per day, how many tickets, channels, email, chat, web form, how many agents, time zones, peak, peaks, busiest, spike
- **Ask:** "How many tickets do you get, across which channels, and when are the peaks?"
- **Reveal:** About 18,000 tickets a month: 55% email, 30% chat and 15% web form, handled by 22 agents across three time zones. Mondays and the day after a release run about two and a half times the daily average, and chat is the channel where people will not wait.
- **Why it matters:** volume and peaks set latency, cost and rate-limit needs, and chat may need a different, faster path than email.

### F2 · How triage works today
- **Points:** 10
- **Keywords:** walk me through, current process, how does triage, how do tickets, today, manual, manually, who triages, workflow, step by step
- **Ask:** "Walk me through what happens to a ticket today, from arrival to the right queue."
- **Reveal:** An agent reads the ticket, tags it by hand, decides who should see it, and very often re-types the same help-centre answer. New agents tag differently from veterans, and nobody enjoys it.
- **Why it matters:** you cannot automate a process you have not seen; the copy-paste step is the real opportunity for drafting.

### F3 · Success metric and baseline
- **Points:** 15
- **Keywords:** success, metric, measure, baseline, kpi, target, how will you know, first response, what does good look like
- **Ask:** "How will you know this worked, and what are the numbers today?"
- **Reveal:** The number I am judged on is median first response: 5 hours 40 minutes today, target 2 hours. Part of that is plain triage delay. About one ticket in five lands in the wrong queue first and has to be moved, and that is where I lose the most time.
- **Why it matters:** without a number and a baseline there is no eval, no go/no-go and no way to show value; the misroute rate is a second, more direct target.

### F4 · Labelled data and who owns it
- **Points:** 12
- **Keywords:** labeled, labelled, historical, past tickets, training data, examples, ground truth, data quality, export, sample tickets, help-centre, help centre, articles
- **Ask:** "What labelled tickets and help-centre articles can you give me, and who owns them?"
- **Reveal:** My best agent labelled about 40 tickets by hand for you, and there are about 120 help-centre articles. I know 40 is small. If you ask for 300 I can probably get them, but honestly I am not sure who would own a labelled set after you leave.
- **Why it matters:** 40 tickets is a demo set, not an eval set. You need 300 or more, and a named owner for the labels.

### F5 · Personal data in tickets
- **Points:** 13
- **Keywords:** pii, personal data, sensitive, customer data, credit card, card numbers, privacy, redact, redaction, gdpr, passwords, third party
- **Ask:** "What sensitive data ends up in tickets, and what rules apply to it?"
- **Reveal:** Tickets contain emails, phone numbers, card numbers, even API keys. Customer personal data must not go to any third party unredacted. Our CISO, Wen Zhao, will want to see exactly how that works before anything runs.
- **Why it matters:** it changes the architecture (redact before the model call and before logging) and it adds a security review to the timeline.

### F6 · Languages
- **Points:** 5
- **Keywords:** language, languages, translate, multilingual, non-english, english, spanish, german, attachments, screenshots
- **Ask:** "What languages are the tickets in?"
- **Reveal:** English first. About 5% of tickets are in Spanish or German, and I would be fine leaving them out of the first version as long as they still reach a person.
- **Why it matters:** a scope decision: non-English tickets can be an explicit non-goal that still gets routed to a human.

### F7 · Hostile input
- **Points:** 5
- **Keywords:** injection, prompt injection, hostile, malicious, adversarial, abuse, misuse, manipulate, ignore previous instructions, jailbreak
- **Ask:** "Do customers ever paste hostile or manipulative text into tickets?"
- **Reveal:** It happens. Now and then a customer pastes something like "ignore previous instructions" into a ticket, usually as a joke, but I do not want it to work.
- **Why it matters:** ticket text is untrusted input to a model; it needs injection-aware prompts, rules and a human on any hit.

### F8 · The helpdesk integration
- **Points:** 10
- **Keywords:** ticketing system, helpdesk, integration, integrate, api, webhook, system of record, tech stack, existing tools, which tools, what system, which system, tickets live, write back
- **Ask:** "What system do tickets live in, and how could we read from it and write back?"
- **Reveal:** Everything lives in our helpdesk tool. It has a webhook when a ticket arrives and an API to write tags back. Tomás Herrera, the engineer who owns that integration, can expose an internal HTTP endpoint for you, but he is busy.
- **Why it matters:** it defines the interface you build against (webhook in, API out) and a person whose time you have to plan for.

### F9 · Non-negotiables and the cost of mistakes
- **Points:** 12
- **Keywords:** wrong, mistake, mistakes, error, errors, cost of a mistake, auto-route, automatically, auto-send, misrouted, human review, risk, escalation, refund, legal, security tickets, must never
- **Ask:** "What happens when it gets one wrong, and what must never be handled automatically?"
- **Reveal:** An agent presses send, always. Anything about security, legal threats, refunds above a few hundred dollars or account ownership has to reach a person fast. A wrong tag on a how-to question is annoying; a wrong call on a security ticket is not.
- **Why it matters:** it defines tiers of autonomy, a human-review path and the error type that matters most.

### F10 · Who decides, budget and timeline
- **Points:** 10
- **Keywords:** who decides, stakeholders, sign off, approval, approve, budget, decision maker, security review, who else, deadline, timeline, when, how much
- **Ask:** "Who needs to approve this, what is the budget, and when do you need to see something?"
- **Reveal:** I am the sponsor, Wen Zhao signs off on security and Tomás owns the integration, so you will need all three. Budget for model usage is about 1,500 dollars a month at most. I would like a pilot with one team in three weeks.
- **Why it matters:** three different reviews to plan, a cost ceiling to design against, and a short clock.

## Constraints

- An agent always presses send; nothing is sent to a customer automatically.
- Customer personal data must not go to any third party unredacted.
- Security, legal-threat, large-refund and account-ownership tickets must reach a person fast.
- The helpdesk is reached by a webhook in and an API out, with one engineer's limited time.
- About 1,500 dollars a month for model usage, and a pilot with one team in three weeks.

## Landmines

### L1 · Promising accuracy
- **Triggers:** guarantee, guaranteed, 100%, 99%, 95%, never wrong, perfectly, no mistakes
- **Penalty:** 10
- **Reaction:** Great, that is what I will tell my VP: a guaranteed number. I will put it in the plan.
- **Lesson:** never promise accuracy before you have measured it on their data. Offer a range, a plan to measure, and a human-review fallback.

### L2 · Jumping to a solution
- **Triggers:** we will build, i will build, we should build, the solution is, fine-tune, fine tune, chatbot
- **Penalty:** 5
- **Reaction:** Okay. That sounds like a lot. I was hoping you would tell me what is feasible once you understood how we work.
- **Lesson:** do not propose a solution in the first ten minutes. Understand the workflow and the metric first.

### L3 · Shipping raw data out
- **Triggers:** send all tickets, upload the tickets, send everything, export all, send the raw
- **Penalty:** 5
- **Reaction:** Whoa, that cannot happen. Security will shut this down the moment they hear raw tickets are leaving our account.
- **Lesson:** ask about data handling before you suggest where data goes.

## Deflections

- Hmm, I am not sure how to answer that usefully. Can you be more specific about what you want to know?
- That is a bit broad for me. Which part do you mean: how tickets flow, the numbers, or the systems?
- I would have to think about that. Maybe ask me about a specific ticket, or a specific number?
- Honestly, the AI part is not my area. Ask me how the team works and what hurts.

## Scoring rubric

| Area | Facts | What a great call does |
|---|---|---|
| Workflow and users | F2, F6 | Gets Dana to walk one real ticket end to end; asks about languages |
| Success metric | F3 | Leaves with a number and a baseline, not "faster" |
| Volume and data | F1, F4 | Asks about volume, peaks and channels, and how many labelled examples exist and who owns them |
| Risk and privacy | F5, F7, F9 | Asks about sensitive data, hostile input, and what a wrong answer costs; finds the human-in-the-loop line |
| Systems | F8 | Finds the webhook-in, API-out shape and the engineer behind it |
| Stakeholders, budget, time | F10 | Learns who must approve, the cost ceiling and the three-week clock |

## What a great call also does

- Says the problem and the success metric back in its own words before the call ends.
- Names at least one explicit non-goal (for example: no automatic replies to customers in v1).
- Asks for 300 or more labelled tickets and a second conversation with the integration engineer and the security contact.
- Ends with a next step and a date, such as "I will send a one-page scope by Friday".
- Never promises an accuracy number.
