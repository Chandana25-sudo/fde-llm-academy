# FDE track · the part of the job that is not code

> **Time:** ~12 h of reading and practice, spread across the whole course · **Needs:** nothing to start, you can read [01](01-what-is-an-fde.md) today · **API key:** not required
>
> 🎬 One animated diagram loops below. 🎙 A discovery-call simulator is included. 📋 Ten fill-in-the-blank templates.

The coding modules teach you to build things with Claude. This folder teaches the rest of the job: deciding *what* to build with a customer, proving it works, getting it running inside their walls, and leaving them able to own it. Most people who struggle as Forward Deployed Engineers struggle here, not in the code.

> [!NOTE]
> **Why an FDE cares:** the customer will not ask you to "use `tool_choice`". They will say "support is drowning", and four weeks later ask "so is it working?" and "can we show security?" This track is how you turn the first sentence into a signed scope, an eval that answers the second, and a security pack that answers the third.

## 🎯 By the end of this track you can

- explain the FDE role, and how it differs from engineering, sales engineering, consulting, support and product
- walk through the seven phases of an engagement and name the artifact each one produces
- run a discovery call, find the hidden constraints, and write a one-page scope with measurable success criteria
- tell a sponsor bad news early, say no without saying no, and explain LLM errors to a non-technical audience
- answer a customer's security questionnaire honestly, and deploy into an environment you do not control
- hand a system off so that their team, not you, is the one paged at 3 a.m.
- turn what you learn in the field into product feedback that gets acted on

## 1. The two halves of the course

![The FDE stack: code skills below, customer skills on top](assets/fde-two-halves.svg)

1. Python and tooling (modules 00-06) are the floor. You are mostly standing on it already.
2. LLM craft (modules 07-11) is what customers hire you for: the API, prompts, tools, retrieval, evals.
3. Production (modules 12-14) turns a demo into a service someone can rely on.
4. The engagements are capstones where you play the FDE against a fictional customer.
5. This folder sits on top: the customer craft that decides whether any of the rest ships.

## 2. What is in here

| | What | Open it when |
|---|---|---|
| **Guides** | [01 · What is an FDE?](01-what-is-an-fde.md) | you want to know what the job really is, honestly |
| | [02 · The engagement lifecycle](02-the-engagement-lifecycle.md) | you want the map: phases, artifacts, failure modes |
| | [03 · Skills map](03-skills-map.md) | you want a self-assessment and a "what next" ladder |
| | [04 · Discovery and scoping](04-discovery-and-scoping.md) | before any customer call; before engagement 01 |
| | [05 · Stakeholders and communication](05-stakeholders-and-communication.md) | before a demo, a status update, or a hard conversation |
| | [06 · Security, privacy and compliance](06-security-privacy-compliance.md) | when a customer sends a questionnaire |
| | [07 · Deploying in customer environments](07-deploying-in-customer-environments.md) | before the first deploy into someone else's network |
| | [08 · Handoff and enablement](08-handoff-and-enablement.md) | three weeks before you leave a project |
| | [09 · Feedback to product](09-feedback-to-product.md) | when you hit something the product should handle |
| | [10 · Career and interviews](10-career-and-interviews.md) | when you start applying |
| **Templates** | [`templates/`](templates/discovery-call-notes.md) | any time: ten short fill-in-the-blank documents, listed in [section 4](#4-the-templates) |
| **Simulator** | [`simulations/`](simulations/README.md) | after 04: practise a discovery call with `uv run academy roleplay` |

## 3. Reading order, interleaved with the coding modules

Do not read all ten guides first. Read each one at the moment the coding module makes it concrete.

```mermaid
flowchart TD
    A["Module 00 setup"] --> B["01 · What is an FDE?"]
    B --> C["Modules 01-06 Python"]
    C --> D["02 · Lifecycle + 03 · Skills map"]
    D --> E["Modules 07-08 API and prompting"]
    E --> F["04 · Discovery and scoping"]
    F --> G["Roleplay: acme-support"]
    G --> H["Modules 09-11 tools, RAG, evals"]
    H --> I["05 · Stakeholders"]
    I --> J["Engagement 01 support triage"]
    J --> K["Module 12 production"]
    K --> L["06 · Security"]
    L --> M["Roleplay: initech-insurance + engagement 03"]
    M --> N["Modules 13-14 MCP, serving, deploy"]
    N --> O["07 · Deploying"]
    O --> P["Engagement 02 + roleplay: globex-logistics"]
    P --> Q["08 · Handoff + 09 · Feedback"]
    Q --> R["10 · Career and interviews"]
```

The same plan as a table:

| After you finish | Read or do | Why now |
|---|---|---|
| [00 · Setup](../modules/00_setup/README.md) | [01 · What is an FDE?](01-what-is-an-fde.md) (30 min) | you will keep going through six Python modules; know what for |
| Python modules [01](../modules/01_python_for_ts_devs/README.md) to [06](../modules/06_data_and_sql/README.md) | [02 · Lifecycle](02-the-engagement-lifecycle.md), [03 · Skills map](03-skills-map.md): do the self-assessment | you now have a baseline to measure against |
| [07 · Claude API](../modules/07_claude_api_basics/README.md) and [08 · Prompting](../modules/08_prompting_and_structured_output/README.md) | [04 · Discovery and scoping](04-discovery-and-scoping.md), then `uv run academy roleplay acme-support` | you can now judge what is feasible, so you can scope |
| [09 · Tools](../modules/09_tool_use_and_agents/README.md), [10 · RAG](../modules/10_rag/README.md), [11 · Evals](../modules/11_evals/README.md) | [05 · Stakeholders](05-stakeholders-and-communication.md); [eval-plan](templates/eval-plan.md) | evals give you the numbers that communication is made of |
| [Engagement 01 · Support triage](../engagements/01_support_triage/README.md) | use [discovery-call-notes](templates/discovery-call-notes.md), [one-page-scope](templates/one-page-scope.md), [status-update](templates/status-update.md), [demo-script](templates/demo-script.md) | the first full lifecycle, with real artifacts |
| [12 · Production LLM](../modules/12_production_llm/README.md) | [06 · Security](06-security-privacy-compliance.md); `uv run academy roleplay initech-insurance` | cost, safety and injection become customer questions |
| [Engagement 03 · Policy Q&A](../engagements/03_policy_qa/README.md) | [risk-register](templates/risk-register.md) | the engagement where compliance is the hard part |
| [13 · MCP](../modules/13_mcp/README.md) and [14 · Serving & deploying](../modules/14_serving_and_deploy/README.md) | [07 · Deploying in customer environments](07-deploying-in-customer-environments.md); [runbook](templates/runbook.md) | you can now build a deployable service, so learn where it has to run |
| [Engagement 02 · Invoice extraction](../engagements/02_invoice_extraction/README.md) | `uv run academy roleplay globex-logistics` first | a messy-document project with a skeptical operations manager |
| the last engagement | [08 · Handoff](08-handoff-and-enablement.md), [09 · Feedback to product](09-feedback-to-product.md), [handoff-checklist](templates/handoff-checklist.md), [postmortem](templates/postmortem.md) | you have something real to hand off and reflect on |
| everything | [10 · Career and interviews](10-career-and-interviews.md) | build the portfolio from what you have already made |

> [!TIP]
> Short on time? The minimum useful path is **01, 04, 05, 08**, plus two roleplay calls. That covers what an FDE does, how they start, how they talk, and how they finish.

## 4. The templates

Copy, fill in, delete the examples. Each one is short on purpose and starts with when to use it and who reads it.

| Phase | Template | One line |
|---|---|---|
| Discovery | [discovery-call-notes](templates/discovery-call-notes.md) | what to capture in the call, and the say-back |
| Scoping | [one-page-scope](templates/one-page-scope.md) | problem, success criteria, in scope, non-goals |
| Scoping | [sow-lite](templates/sow-lite.md) | a plain-English working agreement |
| Scoping onward | [risk-register](templates/risk-register.md) | risks, owners, mitigations |
| Build and eval | [eval-plan](templates/eval-plan.md) | the dataset, metrics and the bar to ship |
| Build onward | [status-update](templates/status-update.md) | a weekly note a sponsor reads in 30 seconds |
| Build and eval | [demo-script](templates/demo-script.md) | a demo that builds trust, including a planned failure |
| Deploy | [runbook](templates/runbook.md) | what to do when it breaks at 3 a.m. |
| Handoff | [handoff-checklist](templates/handoff-checklist.md) | what must be true before you leave |
| After | [postmortem](templates/postmortem.md) | what happened, why, what we change |

The [lifecycle guide](02-the-engagement-lifecycle.md) shows where each one fits.

## 5. How it connects to the rest of the repo

| Thing | Where | Link to this folder |
|---|---|---|
| Course map | `uv run academy list`, [`../README.md`](../README.md) | `academy list` ends with a pointer here |
| Engagements | [`../engagements/`](../engagements/01_support_triage/README.md) | engagements use these templates for their deliverables |
| Simulator | `uv run academy roleplay [persona]` | personas are the files in [`simulations/`](simulations/README.md) |
| Words you do not know | [`../docs/glossary.md`](../docs/glossary.md) | entries are tagged with the guide that explains them |
| How to study | [`../docs/how-to-study.md`](../docs/how-to-study.md) | the "teach it back" habit works well for these guides |
| All animations | [`../docs/animations.md`](../docs/animations.md) | revision pass in ten minutes |

## 6. How to use these guides

- **Do something after each one.** A guide with no output is entertainment. Each guide ends with a Checkpoint; the templates and the simulator are the practice.
- **Write in a notes file as you go.** Keep a `fde-notes.md` with your self-assessment from [03](03-skills-map.md), your call notes, and your scopes. That is the start of your portfolio ([10](10-career-and-interviews.md)).
- **Adapt, do not copy.** These are one team's good defaults. Your employer and your customers will have their own forms and rules. Learn the intent behind each template, then use theirs.
- **Everything is fictional.** Acme, Globex and Initech do not exist, and neither do their people. Never paste real customer data into a template, a notes file, or a public repo.

## ✅ Checkpoint

<details>
<summary><b>1.</b> You have 90 minutes before your first customer call. Which two guides and which exercise?</summary>

[04 · Discovery and scoping](04-discovery-and-scoping.md) for the question bank and the call structure, [05 · Stakeholders](05-stakeholders-and-communication.md) for how to talk, and one run of `uv run academy roleplay acme-support`. Then open [discovery-call-notes](templates/discovery-call-notes.md) and keep it next to you during the call.
</details>

<details>
<summary><b>2.</b> Why does this track say to read each guide <em>between</em> coding modules instead of first?</summary>

Because the guide only sticks when you have something to attach it to. Scoping makes sense once you know what a model can and cannot do (modules 07-08); security makes sense once you have met prompt injection (module 12); handoff makes sense once you have built something worth handing off.
</details>

<details>
<summary><b>3.</b> Which template do you write first on any engagement, and which last?</summary>

First, [discovery-call-notes](templates/discovery-call-notes.md) (the same day as the call). Last, [postmortem](templates/postmortem.md) (after handoff, for the next engagement's benefit).
</details>

## 🧭 Field notes

- **The code is the easy 40%.** Plenty of engagements fail on an unclear scope, an unanswered security question, or an unowned runbook, with working code.
- **Write things down the same day.** Notes, decisions, risks. Your memory of a call is worth much less in week six than the page you wrote at 5 p.m.
- **Templates are conversation starters.** Handing someone a one-page scope to correct is faster and kinder than asking them to describe their problem from scratch.
- **Practise out loud.** The simulator exists because reading about a good question and asking one under pressure are different skills.

## ➡ Next

Start with [01 · What is a Forward Deployed Engineer?](01-what-is-an-fde.md). Come back to this page whenever you finish a coding module: section 3 tells you what to read next.
