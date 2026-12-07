# Discovery-call simulator

> **Time:** ~30 min per call · **Needs:** [04 · Discovery and scoping](../04-discovery-and-scoping.md) · **API key:** not required (offline mode works fully)
>
> 🎬 One animated diagram loops below. 🎙 You type the questions; the customer answers in character.

Reading about discovery is not the same as doing it. This simulator gives you a fictional customer who knows things they will not tell you unless you ask well. You get a score, and a list of the questions that would have found what you missed.

## 🎯 After a few rounds you can

- open a call with an outcome question instead of a pitch
- ask for one real example and follow the thread to the workaround
- find the data, security and systems constraints before you promise anything
- recognise the three or four habits that cost you trust in the first ten minutes
- say a problem back in your own words and close with a dated next step

## 1. How it works

![How the simulator works](../assets/fde-roleplay-loop.svg)

1. You ask a question, the way you would on a real call.
2. The simulator checks whether your question is specific enough to unlock a hidden fact.
3. A specific question unlocks a fact. A vague one gets a polite, vague answer.
4. The customer answers in character.
5. Type `/done`. You get a score, the facts you found, and the questions that would have found the rest.

## 2. The three customers

| Persona | Who you meet | The problem | Difficulty | Pairs with |
|---|---|---|---|---|
| [`acme-support`](acme-support.md) | Dana, Head of Support Operations | tier-1 agents spend half their day reading and routing tickets | friendly | [engagement 01](../../engagements/01_support_triage/README.md) |
| [`globex-logistics`](globex-logistics.md) | Rafael, Accounts Payable Operations Manager | thousands of supplier invoices keyed by hand, late fees | medium | [engagement 02](../../engagements/02_invoice_extraction/README.md) |
| [`initech-insurance`](initech-insurance.md) | Elena, Chief Compliance Officer | the business wants an assistant, compliance is worried about data | hard | [engagement 03](../../engagements/03_policy_qa/README.md) |

All three are fictional. Start with Acme, then Globex, then Initech. Initech is hard on purpose: the customer is not trying to help you ship, she is trying to protect the company.

> [!IMPORTANT]
> **Do not read the persona files before you call.** The top of each file (the Briefing) is for you. Everything below the "Spoilers" heading is the customer's hidden knowledge and the scoring rubric. Read it *after* your call, as the answer key.

## 3. Run it

```bash
uv run academy roleplay                      # acme-support, the default
uv run academy roleplay globex-logistics
uv run academy roleplay initech-insurance
```

Names can be shortened to a unique prefix (`uv run academy roleplay glob`).

| Type | What happens |
|---|---|
| any question | the customer answers |
| `/hint` | names an area you have not explored yet (never the answer) |
| `/status` | how many hidden facts you have found so far |
| `/briefing` | shows the briefing again |
| `/done` | ends the call and prints the debrief (so does Ctrl-D) |

Want to script it, for example to see a full debrief in ten seconds?

```bash
printf 'How many tickets per day?\nWalk me through one ticket.\n/done\n' \
  | ACADEMY_MODE=offline uv run academy roleplay acme-support
```

## 4. Offline versus live

| | Offline (default without credentials) | Live (with API credentials) |
|---|---|---|
| Who plays the customer | a deterministic keyword matcher | Claude, following the persona file |
| Cost | free | a few cents per call |
| Same input gives the same call | yes | no |
| Feels like | a text adventure: precise questions win | a real conversation: follow-ups work |
| How the score is kept | keywords you triggered | the model reports which facts it revealed, with keyword matching as a fallback |

`ACADEMY_MODE=offline` forces offline even if you have credentials. The simulator never prints your credentials; see [`docs/api-access.md`](../../docs/api-access.md) if you want to enable live mode.

Offline, this is exactly what happens to each question:

```mermaid
flowchart TD
    Q["Your question"] --> N["lowercase, whole-word match"]
    N --> M{"any hidden-fact<br/>keyword present?"}
    M -->|yes| T["take the best 2 facts<br/>most keyword hits first"]
    T --> R["customer reveals them"]
    M -->|no| D["a polite deflection"]
    Q --> L{"landmine phrase?"}
    L -->|yes| P["customer reacts<br/>score drops"]
```

Two consequences: a vague question ("tell me more") unlocks nothing, and a question that asks about three things at once gets at most two answers. Ask one clear thing at a time.

## 5. How you are scored

- Every hidden fact is worth points; each persona adds up to **100**.
- A **landmine** (promising accuracy, calling it easy, asking for real data on day one) costs 5 to 10 points and the customer reacts to it.
- The debrief lists facts found, facts missed, the question that would have found each one, the customer's answer, and why it matters to the project.
- It also prints a rubric by area, and a short list of what a great call does that no keyword can measure (saying the problem back, naming a non-goal, proposing a dated next step). Judge those yourself, honestly.

| Score | What it means |
|---|---|
| 85 and up | you would walk into the real call well prepared |
| 65 to 84 | you found the main risks; read what you missed |
| 40 to 64 | you asked about the workflow but skipped big areas |
| below 40 | slow down and ask open, specific questions |

## 6. A practice plan

1. **Round 1, cold.** No notes. Just see what happens. Read the debrief carefully and the persona's spoilers.
2. **Round 2, with the checklist.** Open the [question bank](../04-discovery-and-scoping.md#4-the-question-bank) and run the same persona again. You will know some answers now. Pretend you do not. Ask the way you would if you did not.
3. **Round 3, for the habits.** Aim for 85+ *and* a clean landmine list. Finish by saying the problem back and proposing a dated next step.
4. **Then the next persona.** Fill in a [discovery-call-notes](../templates/discovery-call-notes.md) page during the call, and a [one-page scope](../templates/one-page-scope.md) after it.

## 7. Write your own persona

A persona is one Markdown file in this folder. The simulator reads these sections by heading, so keep the names:

| Section | Needed | What goes in it |
|---|---|---|
| `# Title` | yes | the first `#` line is the title |
| `## Briefing` | yes | what the learner reads before the call (no spoilers) |
| `## Persona card` | yes | bullets `- **id:**`, `customer`, `speaker`, `role`, `style` (the id should match the file name) |
| `## Opening` | yes | a `> "quoted"` line: what the customer says first |
| `## The business problem` | yes | the situation, used by the live customer |
| `## Hidden facts` | yes | one `### F1 · Title` block per fact, with the fields below |
| `## Constraints` | no | plain bullets the live customer lives with |
| `## Landmines` | no | `### L1 · Title` blocks with `Triggers`, `Penalty`, `Reaction`, `Lesson` |
| `## Deflections` | no | bullets the offline customer cycles through when nothing matches |
| `## Scoring rubric` | no | a table: `| Area | Facts | What a great call does |` |
| `## What a great call also does` | no | bullets for habits the matcher cannot score |

Each fact needs `- **Points:**` (all facts add to 100), `- **Keywords:**` (comma separated words or phrases), `- **Ask:**` (an example question that must unlock it), `- **Reveal:**` (what the customer says, in first person) and `- **Why it matters:**`.

Tips from the three shipped personas:

- Use keywords a real learner would type, in several phrasings ("walk me through", "step by step", "today").
- Avoid keywords that are too common ("data", "system") unless the fact is meant to fire on them.
- The tests in `tests/test_roleplay.py` check every shipped persona: facts add up to 100, every fact is in the rubric, each `Ask` unlocks its own fact, and vague questions unlock nothing. Run `uv run pytest tests/test_roleplay.py` after you add one.

Back to the [fde hub](../README.md).
