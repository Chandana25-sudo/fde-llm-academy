# Engagement 03 · Policy Q&A with citations

> ⬅ **Previous step:** [Engagement 02 · Invoice extraction pipeline](../02_invoice_extraction/README.md) — there the danger was a wrong number. Here it is a **confident wrong answer**, and the cure is the same: never trust the model alone, check what you can in code, and measure the rest.
>
> **Phase:** capstone  ·  **Time:** ~8 h  ·  **Needs:** modules 02, 08, 10 (RAG) and 11 (evals); engagements 01–02 help  ·  **API key:** not required (offline mode)
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline. ✅ The tests are your progress bar. 🧑‍💼 You play the Forward Deployed Engineer.

## 🎯 By the end of this engagement you can

- turn a customer's horror story ("our last chatbot invented a policy") into success metrics that make it **measurably** impossible
- chunk a policy library by its own structure, so every answer can cite a clause number
- build a keyword (**BM25**) search, set a refusal threshold from data, and measure recall and MRR
- prompt for **answers with quotes**, and verify every citation and quote in code, without asking the model to grade itself
- make refusal a first-class outcome: free when nothing matches, honest when the model declines, automatic when verification fails
- evaluate **faithfulness**: false-answer rate, citation accuracy, over-refusal, and what the verification cannot see
- decide with evidence whether keyword search is enough, or when to move to embeddings

> [!NOTE]
> **Why an FDE cares:** "chat with your documents" is the demo every customer has seen and the project
> that fails most often in production. The demo answers the easy questions beautifully. The customer's
> bad day is the question the documents *don't* answer, where a fluent model gives a plausible,
> confident, wrong reply and an employee acts on it. Your job is to build the system that says
> "I don't know" on purpose, and to prove with numbers how often it does so correctly.

---

## How this engagement works

You are the FDE. The customer is **Tidewater Engineering**, a fictional 1,800-person engineering
consultancy. You read their email, interview them, agree a scope, then **build the assistant in six
stages**. Each stage ends with tests you can run (the offline fake-client style of module 07) and a
lesson that shows the finished behaviour.

| Stage | You do | Exercises | Lesson | ~Time |
|---|---|---|---|---|
| **A** | Read the kickoff, discovery notes, scope, timeline and architecture (this page) | none | — | 1 h |
| **1** Library | Chunk six policies by section so each answer can cite a clause | 1 | `lesson_01` | 1 h |
| **2** Search | BM25 retrieval, a refusal threshold, retrieval metrics | 2–3 | `lesson_02` | 1.5 h |
| **3** Ground | Numbered sources, quotes, citation checks in code | 4–6 | `lesson_03` | 2 h |
| **4** Refuse | One question end to end: answer or say so | 7–8 | `lesson_03` | 1 h |
| **5** Evaluate | Faithfulness, citation accuracy, false answers | 9 | `lesson_04` | 1 h |
| **6** Decide | Is keyword search enough? Diagnose the misses | 10 | `lesson_02`, `lesson_04` | 0.5 h |

The engagement is **self-contained**: it does not import any module. Everything it needs beyond the
exercises (the types, a complete BM25 helper, the answering prompt, a price table, six fictional
policies, 31 evaluation questions and an offline stand-in model) is given in
[`policy_kit.py`](policy_kit.py) and [`data/`](data/). If a step feels rusty, these are the refreshers:

| If you need a refresher on | Read |
|---|---|
| Pydantic models and validation | [Module 02 · Types & Pydantic](../../modules/02_types_and_pydantic/README.md) |
| structured outputs, prompt layout, XML tags | [Module 08 · Prompting & structured output](../../modules/08_prompting_and_structured_output/README.md) |
| chunking, BM25, embeddings, citations, grounding | [Module 10 · RAG](../../modules/10_rag/README.md) |
| datasets, graders, LLM-as-judge | [Module 11 · Evals](../../modules/11_evals/README.md) |
| cost, caching, prompt injection | [Module 12 · Production LLM engineering](../../modules/12_production_llm/README.md) |
| the FDE role, scoping, handoff | [FDE track](../../fde/README.md) |

> [!TIP]
> This engagement reuses the habits of the other two: **an eval before a prompt** (01), **checks in
> code before trust** (02). If you have not done them, skim their READMEs first. The new idea here is
> that *refusing* is a feature you test.

---

# Part A · The engagement

## A1. The kickoff email

> **From:** Marguerite Osei, Director of People Operations, Tidewater Engineering
> **To:** you
> **Subject:** An assistant for policy questions (please read the last paragraph first)
>
> Hi,
>
> Our helpdesk (six people, covering HR, IT and Finance questions) answers about **3,200 policy
> questions a month**. Roughly 60 % are the same questions again: how many days of leave, what is the
> hotel cap, when do I report a phishing email. The answers are in our policies, but nobody reads a
> 20-page PDF, and our people end up asking the helpdesk, who go and look it up.
>
> I would love a chat assistant that answers from the policies **and tells the employee which clause
> it came from**. Kofi Brandt on the IT service desk can put it into our chat tool. We have six
> policies ready for a pilot: travel and expenses, leave, remote work, IT security, procurement and
> the code of conduct.
>
> Now the last paragraph. Last year a vendor demoed a chatbot to us that, when asked about a
> bereavement day for a distant cousin, **invented a "3-day cousin leave" that does not exist**. Two
> people planned around it. Our counsel, Ilse Verhoeven, will not sign off on anything that can do that
> again, and she does not want the assistant giving legal advice. If the policies do not say it, I
> want it to **say it does not know and point to a person**. I would rather have a polite "I can't
> find that" than a clever wrong answer.
>
> We have about 31 sample questions our helpdesk wrote, including some trick ones. Pilot in three
> weeks? Budget is modest.
>
> Marguerite

> [!IMPORTANT]
> Read the last paragraph before anything else, as she asks. Underline **"invented"**, **"does not
> exist"**, **"I would rather have a polite 'I can't find that'"**. Those three phrases are your
> primary metric, your design principle and your acceptance test.

## A2. Discovery notes

After calls with Marguerite, Kofi (chat integration) and Ilse (counsel):

| Topic | What we learned | So what for the build |
|---|---|---|
| Volume | ~3,200 questions a month, 60 % repeats; six helpdesk staff | tiny cost; the value is helpdesk time and consistent answers |
| The fear | an invented policy, acted upon | the headline metric is the **false-answer rate** on questions the policies do not cover |
| Citations | employees and auditors want the clause number | cite `TRV-2.3`, not a vague "the policy says" |
| Document set | six policies now; ~40 in the full library, PDF and Word; versions and effective dates matter | chunk by the policy's own sections; carry the policy id and version |
| Out of scope for answers | legal advice, salary, individual cases | the assistant declines; a human answers |
| Eval data | 31 questions from the helpdesk, 8 deliberately unanswerable | a demo set: ask for 200+ real questions with the helpdesk's answers |
| Integration | chat tool, internal service desk API | deliver `ask(...)` as a pure function; Kofi wraps it |
| Languages | English now; ~15 % of staff would ask in German or Spanish | keyword search will struggle with that: note it for the embeddings decision |
| Unknowns | who updates the library when a policy changes? what happens to old versions? | the risk register ([template](../../fde/templates/risk-register.md)) |

> [!WARNING]
> **31 questions are a demo set, not a benchmark.** Eight unanswerable questions cannot show a
> false-answer rate of 1 %: one miss is 12.5 points. They are enough to find bugs and prove the
> mechanism. Ask the helpdesk for their last 200 real tickets with the answers they gave, and **keep
> them out of your prompt-tuning** so the eval stays honest. See
> [Discovery & scoping](../../fde/04-discovery-and-scoping.md).

## A3. The one-page scope

(Template: [`one-page-scope.md`](../../fde/templates/one-page-scope.md).)

**Problem.** Three thousand policy questions a month are answered by people looking things up. Answers
vary, and the one tool they tried invented a policy.

**In scope.** Answer questions from six policies, citing clause ids; decline anything the policies do
not clearly answer; verify every citation in code; log the cost; an evaluation set with faithfulness
metrics; a cost estimate; a decision note on keyword search versus embeddings.

**Out of scope.** Legal advice or interpretation of contracts. Individual-case decisions (leave
approvals, expense disputes). Languages other than English. Ingesting PDFs and Word files (the pilot
uses text). Tracking policy version changes. A chat user interface.

**Success metrics.**

| Metric | Target | Measured by |
|---|---|---|
| **False-answer rate** (unanswerable questions that get an answer) | 0 on the eval; ≤ 1 % in a 200-question audit | `evaluate_qa`, exercise 9 |
| Unverified text shown to an employee | 0 | by design: `rejected` never shows the answer |
| Citation hit rate (a cited clause is the right one) | ≥ 95 % | same |
| Answer accuracy on answerable questions | ≥ 85 % at launch | same, plus a helpdesk review of 50 answers |
| Over-refusal (a good question refused) | ≤ 15 % | same: the price of safety, reported openly |
| Retrieval recall@4 | ≥ 90 % | `evaluate_retrieval`, exercise 3 |
| Model cost | ≤ $0.01 per question | `QAResult.cost_usd`, summed |
| p95 latency | ≤ 6 s | handler timing |

**Assumptions and risks.** Policy text is supplied as clean text. Policies change: a stale index gives
confidently out-of-date answers, so re-index on every release. The helpdesk's answers are the ground
truth, and they are human.

## A4. The timeline

```mermaid
gantt
    title Tidewater policy assistant: three weeks to a pilot
    dateFormat  YYYY-MM-DD
    axisFormat  %b %d
    section Discover
    Kickoff, counsel and IT service desk    :a1, 2027-03-01, 3d
    Scope and the "never invent" metric     :milestone, m1, 2027-03-04, 0d
    section Build
    Chunking and search, retrieval eval     :b1, 2027-03-04, 4d
    Grounded answers and verification       :b2, after b1, 4d
    Refusal paths and the eval set          :b3, after b2, 3d
    section Ship
    Shadow mode with the helpdesk           :c1, after b3, 4d
    Counsel review, runbook, handoff        :c2, after c1, 3d
    Pilot starts                            :milestone, m2, after c2, 0d
```

**Shadow mode** is where you will learn the most: the assistant answers every real question in
private, the helpdesk keeps working, and you read the disagreements together. Bring Ilse into that
review. A lawyer reading twenty real refusals trusts the system far more than any metric.

## A5. The architecture

![The policy Q&A pipeline, end to end](assets/e03-architecture.svg)

1. The employee's question is matched against the policy chunks by keyword.
2. The best few chunks that score high enough become numbered sources.
3. Sources, question, then our reminder last. Everything is escaped as data.
4. Claude answers in a schema: an answer with `[S1]` labels, plus an exact quote per source.
5. Every label exists and every quote is really in its source: the answer may go out.
6. Nothing scored high enough: no model call at all, and no cost.
7. The model itself says the sources do not answer it.
8. A made-up label or a paraphrased quote: the answer is paid for, then thrown away.

The decisions `ask` makes (exercise 8):

```mermaid
flowchart TD
    A["question"] --> B{"blank?"}
    B -->|"yes"| C["ValueError"]
    B -->|"no"| D["retrieve: BM25, k, min_score"]
    D -->|"no hits"| E["status: no_sources<br/>no model call, cost 0"]
    D -->|"hits"| F["answer_question: parse with Answer schema"]
    F -->|"QAError"| G["status: error<br/>refusal text, problem logged"]
    F -->|"answerable is false"| H["status: declined<br/>refusal text"]
    F -->|"answerable"| I{"check_answer"}
    I -->|"problems"| J["status: rejected<br/>refusal text, never the answer"]
    I -->|"clean"| K["status: answered<br/>text + citations"]
```

---

# Part B · The build

Run the tests as you go. They stop at the first failure with a message that tells you what to fix:

```bash
uv run pytest engagements/03_policy_qa -x -q
```

> [!NOTE]
> The `academy test N` shortcut covers modules only. Engagements run with plain `pytest`, as above.

## Stage 1 · Know the library (exercise 1)

Open [`data/policies/`](data/policies/): six short policies, each with an id, a version, an effective
date and numbered sections. Lesson 1 prints one. The unit of meaning in a policy is **the clause**, so
that is the unit of search and the unit of citation:

```mermaid
classDiagram
    class Policy {
        id
        title
        version
        effective
        body
    }
    class Chunk {
        id
        policy_id
        heading
        text
    }
    class Hit {
        chunk
        score
    }
    class Answer {
        answerable
        answer
        quotes
    }
    class QAResult {
        status
        text
        citations
        problems
        cost_usd
    }
    Policy "1" --> "*" Chunk : chunk_policy
    Chunk --> Hit : retrieve
    Hit --> Answer : answer_question
    Answer --> QAResult : check_answer
```

**Exercise 1, `chunk_policy`**: one chunk per `## ` section, with ids like `TRV-2.3`. Sections longer
than a limit are split **between paragraphs**, never inside one, and become `TRV-2.3#1`, `TRV-2.3#2`.

| Design choice | Why |
|---|---|
| chunk by the document's own headings | the clause number is a citation a human can check |
| split only between paragraphs | a cut sentence cannot be quoted verbatim, and verification depends on quotes |
| keep the policy title in what is indexed | `Leave and Time Off Policy` helps a question that names the topic |
| ids encode the policy | the same clause number exists in several policies |

> [!TIP]
> **TypeScript analogy.** `Chunk` is a `readonly` interface; `Hit` is `{ chunk, score }`. BM25 is what
> `lunr` or `minisearch` do for you in a Node app. You are writing the part those libraries hide:
> what to index, what to return, and when to return *nothing*.

## Stage 2 · Find the evidence (exercises 2–3)

BM25 (given complete in `policy_kit.py`, about twenty lines) scores each chunk by how many query words
it contains, how rare those words are in the library, and how long the chunk is. It is the classic
keyword ranker and still a strong baseline.

| Piece | Meaning |
|---|---|
| term frequency | a word that appears more often in a chunk raises its score, with diminishing returns |
| inverse document frequency | a rare word ("sabbatical") matters more than a common one ("policy") |
| length normalisation | a short, focused chunk beats a long one that merely mentions the word |
| score 0 | no query word appears in the chunk at all |

**Exercise 2, `retrieve`**, returns the best `k` chunks that score above a **threshold**, and an empty
list is a normal answer. The threshold is the first refusal mechanism, and it is a trade-off you set
with data (lesson 2 sweeps it on the 31 questions):

| `min_score` | recall@4 | unanswerable questions that still retrieve something |
|---|---|---|
| 0 (anything with a matching word) | 91 % | 6 of 8 |
| **2.0 (our default)** | **91 %** | **4 of 8** |
| 3.0 | 87 % | 3 of 8 |
| 5.0 | 83 % | 2 of 8 |
| 8.0 | 74 % | 0 of 8 |

A high threshold removes the noise and starts losing real questions; no value reaches zero noise
without a large loss of recall. So the threshold is a **cost optimiser** (a free refusal beats a paid
one), not a safety net. The safety net is what comes next.

**Exercise 3, `evaluate_retrieval`**, reports **recall@k** (is every evidence clause in the top `k`?),
**MRR** (how high is the first one?), the misses, and the "noisy" unanswerable questions. Evaluate
retrieval **separately** from answering: if the evidence never reaches the model, no prompt can fix it,
and you need to know which half failed.

## Stage 3 · Ask grounded, and check the answer in code (exercises 4–6)

The prompt gives the model **numbered sources** and asks for two things: an answer with `[S1]`-style
labels, and for each source it cites, one **exact quote**. The quote is what makes the answer
checkable.

![Checking a citation without asking the model](assets/e03-citation-check.svg)

1. The reply cites labels and brings a quote for each source it cites.
2. `parse_citations` reads the labels (exercise 4).
3. Only S1 and S2 were ever offered to the model: S9 was invented.
4. The quote is looked up in the source text, ignoring case and whitespace but not words (exercise 6).
5. One failed check is enough. The model is never asked to grade itself.
6. The employee sees an honest refusal, never the unverified text.

| Check | Problem code | Catches |
|---|---|---|
| no `[S#]` label at all | `no_citation` | an unsupported claim |
| a label that was not offered | `unknown_citation:S9` | an invented source |
| a quote not found in its source | `quote_not_found:S1` | a paraphrase dressed as a quote |
| a quote from a source that was not offered | `unknown_source:S7` | the same, from the other side |
| a cited source with no verified quote | `unsupported_citation:S2` | a citation that points at nothing |

> [!WARNING]
> **What verification does not prove.** A quote can be perfectly real and perfectly irrelevant. Ask
> "Can I expense my gym membership?" and a model that answers "Yes: *keep an itemised receipt for every
> expense above USD 25*" passes every check above. Verification catches **fabrication**. Only the
> evaluation of stage 5 catches **irrelevance**, which is why both exist. Lesson 3 shows exactly this.

**Exercise 5, `build_prompt`**, is the injection defence from engagement 01 in a new setting: escape the
question (an employee, or a pasted email, is untrusted), escape the source text and attributes, number
the sources, never include retrieval scores, and put your reminder **after** the data.

## Stage 4 · Answer, or refuse (exercises 7–8)

![Five ways a question can end](assets/e03-ways-to-answer.svg)

`answer_question` makes at most one call and returns a `QAResult` whose `status` says what happened:

| Status | Model called? | Paid? | Employee sees |
|---|---|---|---|
| `no_sources` | no | no | a refusal and who to ask |
| `declined` | yes | yes | the same refusal |
| `rejected` | yes | yes | the same refusal, never the unverified answer |
| `error` | maybe | maybe | the same refusal; the problem is logged |
| `answered` | yes | yes | the answer, with clause ids |

Notice how many of those end in the *same text*. That is deliberate: from the employee's side there is
one honest "I could not find this", and from yours there are four causes you can count. The cheapest
refusal, `no_sources`, comes first. Money is only spent when there is something to read.

```python
response = client.messages.parse(
    model=ANSWER_MODEL,  # Sonnet to start; the eval decides later
    max_tokens=1500,
    system=ANSWER_SYSTEM,  # "answer only from the sources; quote exactly"
    messages=[{"role": "user", "content": build_prompt(question, hits)}],
    output_format=Answer,  # answerable, answer, quotes
    output_config={"effort": "low"},
)
answer = response.parsed_output  # an Answer, or None
```

**Exercise 8, `ask`**, wraps it all: retrieve, answer, and turn a `QAError` into an `error` result
rather than a crash. An API *outage* is different: it propagates, because that is an incident, not an
answer.

## Stage 5 · Evaluate (exercise 9)

Lesson 4 runs all 31 questions through `ask` twice: with a careful stand-in model, and with one that
has four bad habits planted (an invented label, a paraphrased quote, a missing citation, and a
confident answer to a question the library cannot answer).

| Metric | Careful | With the four faults |
|---|---|---|
| answer accuracy | 91 % | 78 % |
| over-refusal rate | 9 % | 22 % |
| citation hit rate | 100 % | 100 % |
| citation precision | 100 % | 100 % |
| refusal accuracy | 100 % | 88 % |
| **false-answer rate** | **0 %** | **12 %** |
| rejected (unverifiable) rate | 0 % | 11 % |

Read it in this order, as you did the safety recall in engagement 01:

1. **False-answer rate.** The headline. One answered question about the gym is 12 % on this tiny set.
2. **Rejected rate.** How often the model produces something the verifier throws away. Rising? The
   prompt or the model changed.
3. **Citation hit rate and precision.** Is the cited clause the right clause?
4. **Over-refusal and answer accuracy.** The price of safety. Report it openly: a system that refuses
   everything has a perfect false-answer rate and no value.

The three faults the checks caught appear as *over-refusal*, not as wrong answers, because a rejected
answer becomes a refusal. The fourth, the gym, slipped through, and the report names it:
`('Q25', 'false_answer')`.

> [!IMPORTANT]
> **Faithfulness has two halves.** *Is every claim backed by a real quote?* (code checks it,
> `rejected_rate` counts failures.) *Does the answer actually answer the question, and only from the
> sources?* (needs a judgement: here a `must_include` phrase check, in a real engagement an LLM judge
> from [module 11](../../modules/11_evals/README.md) plus a human review of a sample.) Never report one
> without the other.

Two things this eval cannot do, so say them out loud: it uses a keyword proxy for correctness
(`must_include`), and 23 answerable questions cannot measure a 95 % citation rate to within ±5 points.

## Stage 6 · Is keyword search enough? (exercise 10)

![Do we need embeddings yet?](assets/e03-embeddings-decision.svg)

Two of the 23 answerable questions missed retrieval. **Exercise 10, `diagnose_misses`**, asks why:

| Miss | Example | What it means | What to do first |
|---|---|---|---|
| **vocabulary gap** | "My grandmother *passed away*. How much *time off*?" vs the clause on *death* and *leave* | question and policy share no word | **embeddings**: they match meaning, not spelling |
| **ranking miss** | "Are *alcoholic* drinks reimbursed?" vs *alcohol* | words overlap, but other chunks scored higher | stemming, chunk size, `k`, the threshold |

One vocabulary gap in 23 is not a reason to add a vector database. Move from BM25 to embeddings when:

| Signal | Why |
|---|---|
| vocabulary gaps are more than a few percent of **real** questions | keywords cannot fix them |
| users ask in several languages, or in slang | the words never match the policy's words |
| the library grows into the hundreds of documents with overlapping vocabulary | ranking noise dominates |
| the **ranking** misses are already tuned away and recall is still short | nothing cheaper is left |

And what it costs: an embedding model (Anthropic does not offer an embeddings endpoint, so you would
choose a provider or an open model), an index to build and refresh on every policy change, and a second
set of failure modes. The usual compromise is **hybrid search**: BM25 and embeddings combined. Whatever
you choose, the same `evaluate_retrieval` and the same 31 questions tell you whether it was worth it.
The mechanics are in [module 10 · RAG](../../modules/10_rag/README.md).

**Cost** is not the issue here: at 3,200 questions a month, lesson 4 estimates about $7 on Sonnet and
under $1 on Haiku (rough token counts; stage 5 of the invoice engagement shows how to replace them with real
`usage`). The cost that matters is one wrong answer, so choose the model whose false-answer rate
you can defend.

### Ship it: the deliverables

| Deliverable | For | Contains |
|---|---|---|
| a one-page results memo | Marguerite and Ilse | the false-answer rate, the refusal behaviour, the planted-fault demo, what we cannot promise |
| a runbook ([template](../../fde/templates/runbook.md)) | the on-call person | re-index on policy release; what the statuses mean; who to ask when `rejected` spikes |
| the eval set and baseline in the customer's repo | Kofi | so a prompt or model change runs the same gate ([eval plan](../../fde/templates/eval-plan.md)) |
| a [handoff checklist](../../fde/templates/handoff-checklist.md) | the helpdesk lead | who owns the library, the questions and the refusal text |

How a chat service would call it (not part of the exercises):

```mermaid
sequenceDiagram
    participant E as Employee
    participant C as Chat tool
    participant S as ask
    participant K as Claude
    E->>C: question
    C->>S: ask(client, index, question)
    S->>S: retrieve, threshold
    alt nothing found
        S-->>C: no_sources and refusal
    else sources found
        S->>K: numbered sources and question
        K-->>S: Answer with quotes
        S->>S: check_answer
        S-->>C: answered or refusal, plus citations
    end
    C-->>E: reply with clause ids
```

### The engagement journal: decisions to write down

1. **Discovery.** Which sentence in the kickoff email defined the primary metric?
2. **Chunking.** Why sections, and what did splitting a long section cost you?
3. **Threshold.** Which `min_score` did you pick, and what did you give up?
4. **Verification.** Which fault would you have missed without the quote check? Which can it never catch?
5. **Refusal.** Who should the refusal text point to, and who approved the wording?
6. **Eval.** How would you grow the 31 questions to 200 without leaking them into the prompt?
7. **Embeddings.** What evidence would make you add them? Who maintains the index afterwards?
8. **Rollout.** What would make you pull the assistant in the first week?

---

## Things that changed / common traps

> [!WARNING]
> RAG tutorials teach habits that fail the "never invent" test.

| Old habit | Now |
|---|---|
| "Answer from the context" and trust it | demand quotes and verify them in code |
| asking the model "are your citations correct?" | it will confirm its own inventions: use a substring check |
| always answering with the top chunks | refuse when nothing scores, **before** calling the model |
| one blended "accuracy" | false-answer rate, citation accuracy and over-refusal, separately |
| judging retrieval and answering together | evaluate retrieval alone: a miss there is not a prompt problem |
| `temperature=0` for repeatable answers | removed from current models; use a schema, quotes and the eval |
| reaching for embeddings first | diagnose the misses; keyword search plus a threshold often goes far |
| `parsed_output` is always there | it is `None` on a refusal or a cut-off |

---

## 🧪 Run the lessons

The lessons are **reference demos**: they run the finished functions from `solutions.py`, so you can
see the target behaviour (try the exercises first, then compare). Offline they replay a scripted
stand-in model that misbehaves on purpose in four places; live (see `docs/api-access.md`) they call
the real API.

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python engagements/03_policy_qa/lesson_01_library.py` | the six policies, the chunks, the 31 questions |
| 2 | `uv run python engagements/03_policy_qa/lesson_02_retrieval.py` | hits and scores, the threshold sweep, the diagnosed misses |
| 3 | `uv run python engagements/03_policy_qa/lesson_03_grounded_answers.py` | the prompt, a cited answer, three rejections, two refusals, the one that slips |
| 4 | `uv run python engagements/03_policy_qa/lesson_04_eval_and_embeddings.py` | the report card, every failure named, cost, the embeddings decision |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Each function is a stub that raises `NotImplementedError`.
Implement them top to bottom:

```bash
uv run pytest engagements/03_policy_qa -x -q
```

| # | Function | Stage | Teaches |
|---|---|---|---|
| 1 | `chunk_policy` | 1 | structure-aware chunking, paragraph packing, citable ids |
| 2 | `retrieve` | 2 | ranking, a score threshold, an empty list as an answer |
| 3 | `evaluate_retrieval` | 2 | recall@k, MRR, noisy unanswerable questions |
| 4 | `parse_citations` | 3 | reading `[S1]`, `[S1, S2]` and `[S1][S2]` robustly |
| 5 | `build_prompt` | 3 | numbered sources, escaping, the reminder last |
| 6 | `check_answer` | 3 | verifying citations and verbatim quotes in code |
| 7 | `answer_question` | 4 | one call, four statuses, never show an unverified answer |
| 8 | `ask` | 4 | the whole pipeline; a bad reply becomes an error result |
| 9 | `evaluate_qa` | 5 | false answers, citation accuracy, over-refusal, rejected rate |
| 10 | `diagnose_misses` | 6 | vocabulary gap or ranking miss: the embeddings decision |

> [!TIP]
> All the tests use `FakeAnthropic`, so they are instant and free. When you are done (or truly stuck),
> compare with [`solutions.py`](solutions.py). `ACADEMY_SOLUTIONS=1 uv run pytest
> engagements/03_policy_qa` proves the reference answers pass every test.

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> Why ask the model for exact quotes as well as citations?</summary>

A label like `[S1]` is only a claim. An **exact quote** is something code can test: is this string really
in S1? That turns "trust the model's citation" into a substring check. A model that invents a
reference cannot make the invented words appear in the source.
</details>

<details>
<summary><b>2.</b> The model quotes a real sentence from a real policy, every check passes, and the answer is wrong. How is that possible, and what finds it?</summary>

The checks prove the quote **exists** and that the labels are valid, not that the quote **answers the
question**. A near-miss question (the gym) can be "answered" with an unrelated but genuine sentence. Only
the evaluation (unanswerable questions that got an answer, the false-answer rate) and human review of a
sample can find it. That is why the report has both halves.
</details>

<details>
<summary><b>3.</b> A question matches no chunk at all. Why is skipping the model call the best possible refusal?</summary>

It is **free**, **instant** and **cannot hallucinate**: no model is involved. Spending money to ask a model
about text it has not been given can only produce a guess. Decide as much as you can in code before
paying.
</details>

<details>
<summary><b>4.</b> Raising <code>min_score</code> removes noisy retrievals. Why not raise it until there are none?</summary>

Because recall falls too: at 8.0 the noise reaches zero on this set, but recall drops from 91 % to 74 %
and real questions start getting refused. The threshold is an economy measure, not the safety net.
The model's own "I cannot answer" and the verification are the safety net, and the eval tells you if
they hold.
</details>

<details>
<summary><b>5.</b> Your over-refusal rate is 9 % and the false-answer rate is 0 %. Marguerite says "too many refusals". What do you do?</summary>

Look at **which** questions are refused (the report names them) and **why** (retrieval miss or the model
declined). A vocabulary gap points at embeddings; a ranking miss at stemming, chunking, `k`; a model
decline at the prompt. Then change one thing and re-run the same 31 questions: the false-answer rate
must not move. Never trade it for a lower refusal rate without Ilse's agreement.
</details>

<details>
<summary><b>6.</b> When would you add embeddings, and how would you know it paid off?</summary>

When diagnosing the retrieval misses of **real** questions shows that vocabulary gaps (or other
languages) are a meaningful share and the cheap fixes are used up. It paid off if `recall@k` rises on the
same evaluation set, the false-answer rate does not worsen, and the extra index, refresh process and cost
are acceptable to the owner who will maintain them.
</details>

## 🧭 FDE field notes

- **The customer's horror story is your acceptance test.** Turn "it invented a cousin leave" into a
  line on the report ("0 false answers on 8 unanswerable questions, 0 in a 200-question audit") and
  show it to Ilse every week.
- **Refusal text is a product decision**, not a string. Who does it point to, in what tone, in which
  language? Have the helpdesk lead and counsel approve it, and put it in the runbook.
- **Evaluate retrieval and answering separately.** When a number drops, you must know which half moved.
- **Keep the eval honest.** Once questions appear in your prompt they stop measuring anything. Hold out
  a set that nobody tunes on.
- **Policies change.** Version and effective date belong in the index and in the citation. A confident
  answer from last year's policy is as wrong as an invented one.
- **Sample the answered ones.** Silent failures hide in the "answered" bucket. A weekly review of
  twenty answered questions with the helpdesk is the cheapest monitoring there is.
- **Say what you cannot promise.** "Zero invented policies" is a goal you can only claim as "none
  found in N questions".

## ➡ Next

You have now played the FDE on three engagements: a triage copilot, an extraction pipeline and a policy
assistant. Where to go from here:

- the **FDE track**, the non-code half of the job: [`fde/README.md`](../../fde/README.md). Start with
  the [engagement lifecycle](../../fde/02-the-engagement-lifecycle.md) and the
  [skills map](../../fde/03-skills-map.md), and keep the [templates](../../fde/templates/discovery-call-notes.md)
  open for your own projects.
- the **roadmap** for what to practise next and in what order: [`ROADMAP.md`](../../ROADMAP.md), and the
  course overview in [`README.md`](../../README.md).
- the engagements you skipped, or want to redo with a different model or a stricter gate:
  [Engagement 01 · Support-ticket triage copilot](../01_support_triage/README.md) and
  [Engagement 02 · Invoice extraction pipeline](../02_invoice_extraction/README.md).
