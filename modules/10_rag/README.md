# Module 10 · Retrieval-augmented generation (RAG)

> **Phase:** LLM  ·  **Time:** ~8 h  ·  **Needs:** modules 07–08 (API basics, prompting) and 05 (tests)  ·  **API key:** not required (offline mode)
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline — the search engine is plain Python. ✅ The tests are your progress bar.

## 🎯 By the end of this module you can

- decide whether a problem needs retrieval at all — and when "paste the corpus into the prompt" wins
- chunk documents (fixed, overlapping, paragraph-aware) and name the failure mode of each
- implement **BM25** keyword search from scratch and read its scores like a debugger
- build a toy **embedding index** with cosine similarity, and say precisely what real embeddings add
- merge two rankings (hybrid search, reciprocal rank fusion) and explain where a reranker fits
- assemble a context block with source ids, prompt for `[S1]`-style citations, and **verify** them
- make the system **refuse** when the sources do not support an answer — before and after the model call

> [!NOTE]
> **Why an FDE cares:** the first RAG demo always works. Then Acme's HR lead asks "how many PTO days do
> new hires get?", the bot answers "25", and the handbook says 20. Your next sentence decides whether
> you keep the engagement: *"Let me show you which passage it used"* (you logged the retrieved chunk
> ids and the citations) versus *"I'm not sure why it said that"* (you did not). RAG is 80% search
> engineering and 20% prompting, and most "the AI is wrong" tickets are really "the search missed".

---

## 1. Why RAG — and when *not*

A model's weights hold what it read before its **knowledge cutoff**. It has never seen your customer's
wiki, tickets or contracts, and when it lacks a fact it may produce a confident, fluent guess.
Retrieval fixes four things at once:

| Problem | What RAG gives you |
|---|---|
| **Knowledge cutoff** — the model is frozen in the past | fresh documents at question time; re-index instead of retraining |
| **Private data** — Acme's policies are not on the internet | the model reads *their* text, in *their* environment |
| **Hallucination** — fluent guesses | an instruction to answer *only* from sources, plus a refusal path |
| **Auditability** — "where did that come from?" | citations your code can check and a human can open |

But RAG is a *search system you now own* (chunking, indexing, ranking, freshness, permissions). Do not
build one if the corpus fits in a prompt:

```mermaid
flowchart TD
    A["Customer wants answers<br/>from their documents"] --> B{"Total corpus size?"}
    B -->|"under ~100k tokens"| C["Paste it all into the prompt<br/>and cache it (module 12)"]
    B -->|"100k to 1M tokens"| D{"Same corpus asked<br/>many times?"}
    B -->|"over 1M tokens, or it changes hourly"| F["RAG: retrieve the relevant<br/>few thousand tokens"]
    D -->|"yes"| E["Long context + prompt caching<br/>can still beat a retrieval stack"]
    D -->|"no, or answers must cite<br/>exact passages across a huge set"| F
    C --> G["Fewer moving parts,<br/>no retrieval bugs"]
    E --> G
```

> [!TIP]
> **Lesson 1** puts numbers on this. The whole Acme handbook is ~2,400 tokens: pasting it costs less
> than a cent per question. A 5-million-token company wiki does not fit in any context window, so there
> you retrieve. In between, measure.

## 2. The pipeline

Every RAG system, from this module's 200 lines to a managed vector database, does the same seven things.
The top row happens **once** (and again when documents change); the bottom row happens **per question**:

![The RAG pipeline](assets/m10-rag-pipeline.svg)

1. **Ingest + chunk** — read documents, split them into passages.
2. **Index** — store the chunks with a structure that makes search fast (word counts, vectors, or both).
3. A **question** arrives and becomes a search query.
4. **Retrieve** — score every chunk, keep the top *k*.
5. **Assemble** — number the chunks `[S1]`, `[S2]`… and put them in the prompt with the question.
6. **Generate** — Claude answers *from those sources only*.
7. **Cite** — the answer carries `[S1]` markers; your code maps them back to chunk ids and checks them.

> [!TIP]
> **TypeScript analogy.** Steps 1–4 are what MiniSearch, Lunr or Elasticsearch do for a website's search
> box. Steps 5–7 are a template string, a `fetch` and a regex. The "AI" is one `await` in the middle.

## 3. Chunking: where you cut decides what search can find

Retrieval returns **chunks**, never whole documents, so a fact that is cut in half is a fact you cannot
find. Watch the same text under three strategies:

![Chunking with and without overlap](assets/m10-chunk-overlap.svg)

1. A tiny policy with two numbers that must stay whole.
2. **Fixed-size** cuts ignore meaning: `$220` is split into `$22` and `0`.
3. **Overlap** repeats each chunk's edge in the next one, so both numbers appear whole somewhere.
4. **Paragraph-aware** cuts fall between paragraphs: each rule stays intact with no overlap.

```python
chunk_text("Hotel limit: $220 per night.", size=16, overlap=6)  # exercise 2
chunk_paragraphs(markdown_text, max_chars=450)  # exercise 3
```

| Strategy | Strength | Failure mode |
|---|---|---|
| Fixed size (`chunk_text`) | trivial; works on any text | cuts through sentences and numbers |
| Fixed + overlap | rescues facts at the edges | more chunks, duplicate hits, bigger index |
| Paragraph / heading aware | respects the author's structure | one giant paragraph stays giant; needs clean input |
| **Too small** | precise matches | the chunk loses its context ("it" = what?) |
| **Too big** | lots of context | one chunk mixes topics, so its score is diluted and prompts get expensive |

Two habits that matter more than the algorithm: **give every chunk a stable id** (`travel_policy#2`)
so citations are traceable, and keep the **heading with its text** (exercise 3 does) so a chunk knows
what it is about.

## 4. Keyword search with BM25

BM25 ranks chunks by the words they share with the query. It is the default scoring in Lucene,
Elasticsearch and OpenSearch, and its formula is short enough to do by hand:

```
idf(t)      = ln(1 + (N - n_t + 0.5) / (n_t + 0.5))        rare words count more
score(t, d) = idf(t) · f · (k1 + 1) / (f + k1 · (1 - b + b · dl / avgdl))
score(d)    = sum of score(t, d) over the distinct query words
```

`f` is how often the word occurs in the chunk, `dl` the chunk's length. The fraction **saturates** (ten
mentions are not ten times one mention) and **penalises long chunks**. Here is one query turned into
a prompt:

![From a question to the prompt](assets/m10-query-to-prompt.svg)

1. The question is tokenized; stopwords (`what`, `is`, `the`, `per`) are dropped.
2. Every chunk gets a score. Only two even mention a query word.
3. The best *k* are kept and numbered `S1`, `S2`.
4. The prompt is rules + numbered sources + question. The 26 zero-score chunks never reach Claude.

BM25 is fast, free, explainable — and has exactly one weakness: **the question must share words with the
document.** *"How do I get my money back for a taxi?"* finds nothing in a handbook that says "taxis are
reimbursed". Lesson 3 shows the failure and one fix: let Claude rewrite the question in the corpus's
vocabulary before searching.

## 5. Embeddings, hybrid search, reranking

An **embedding** maps text to a vector so that texts with similar *meaning* get similar vectors;
**cosine similarity** measures the angle between two vectors (1.0 = same direction). A learned model
puts "money back" near "reimbursed". Our exercise embedding is a **toy**: hash each word into one slot of a
long vector. It has the right plumbing (embed → index → cosine → top-*k*) but it only sees words, so it
shares BM25's blind spot. Swapping in a real model changes `embed_hash` and nothing else.

> [!IMPORTANT]
> **There is no Anthropic embeddings endpoint.** Embedding models come from other providers — for
> example Voyage AI, Cohere, OpenAI, or open-source sentence-transformer models you run yourself — or
> from a database that embeds for you. Pick one with the customer's data-residency rules in mind.
> This module never calls one; it teaches the part that is the same whichever you choose.

Keyword and vector search fail on *different* questions, so production systems often run both and merge
the lists (**hybrid**), then optionally let a stronger model **rerank** the best candidates:

```mermaid
flowchart LR
    Q["Question"] --> K["BM25 keyword search<br/>top 50"]
    Q --> V["Vector search<br/>top 50"]
    K --> M["Merge with RRF<br/>rank-based, no score maths"]
    V --> M
    M --> R["Reranker (optional)<br/>cross-encoder or Claude<br/>re-orders the top 50"]
    R --> T["Top 3 to 5 chunks"]
    T --> P["Prompt"]
```

**Reciprocal rank fusion (RRF)** scores a chunk `sum(1 / (60 + rank))` over every list that contains
it. It needs only *ranks*, which matters because BM25 scores (0–20) and cosines (0–1) cannot be added.
Lesson 4 works a tiny example by hand.

| Reach for… | When |
|---|---|
| BM25 | exact words matter: part numbers, error codes, names, legal terms |
| Vectors | users paraphrase: "money back" vs "reimbursed" |
| Hybrid | you cannot predict which; this is the usual production answer |
| Reranker | the right chunk is in the top 50 but not the top 5 |

## 6. Assembling the prompt and asking for citations

Retrieval hands you chunks; the prompt turns them into evidence. The structure used in this module
(XML tags, as in module 08):

```text
system:  Answer ONLY from the sources. End every factual statement with a citation like [S1].
         If the sources do not contain the answer, reply with exactly: I can't answer that from the provided sources.

user:    <sources>
         <source id="S1" doc="travel_policy">...chunk text...</source>
         <source id="S2" doc="expense_policy">...chunk text...</source>
         </sources>

         Question: What is the hotel limit per night?
```

Why `S1` and not the chunk id? Short labels are copied reliably, and your internal ids stay private.
After the call, `parse_citations` reads `[S1]` / `[S1, S3]` out of the text and `answer_with_citations`
maps each label back to a chunk id. Two details that separate a demo from a product:

- A label with no matching source (`[S4]` when you sent three) is a **hallucinated citation**. Count
  these (`bad_citations`); a rising count means your prompt or retrieval is drifting.
- An answer with **no** citation is suspicious by default. Log it.

## 7. Refusing: grounded, or a polite "I can't"

Grounding is a decision, not just a prompt. There are two places to say no:

![Grounded or refused](assets/m10-grounded-decision.svg)

1. A question comes in and retrieval **always** runs first.
2. Your code checks the evidence: are there hits, and does the best score clear a threshold?
3. **Yes** → send sources and rules to Claude, which may *still* reply "not in the sources".
4. The prompt forbids outside knowledge and supplies an exact refusal sentence.
5. A good answer cites `[S1]` for each claim; your code verifies the citations exist.
6. **No** → return the refusal yourself, without a model call: cheaper, faster, and it cannot hallucinate.

BM25 scores are relative to *your* corpus (the hotel question scores 11; "What is the parking policy?"
scores 1.7 purely because the word "policy" is everywhere), so the threshold is something you **tune on
real questions** — which is what module 11's evals are for.

## 8. Claude's native citations (a mention, not a dependency)

The Messages API can also produce citations itself. You pass your documents as **`document` content
blocks** with `citations: {"enabled": True}`; the response's text blocks then carry structured `citations`
(the quoted passage and where it is in your document):

```python
docs = [
    {
        "type": "document",
        "source": {"type": "text", "media_type": "text/plain", "data": handbook_text},
        "title": "travel_policy",
        "citations": {"enabled": True},
    }
]
reply = client.messages.create(
    model=MODEL,
    max_tokens=1024,
    messages=[{"role": "user", "content": [*docs, {"type": "text", "text": question}]}],
)
for block in reply.content:
    if block.type == "text":
        for c in block.citations or []:  # char_location for text, page_location for PDFs
            print(c.document_title, c.start_char_index, c.end_char_index, c.cited_text)
```

| | DIY `[S1]` (this module) | Native citations |
|---|---|---|
| Who finds the supporting passage | the model writes the label, you map it | the API returns exact quoted spans and offsets |
| Retrieval | yours (any index) | still yours: you choose which documents to pass in |
| Output format control | full | cannot be combined with structured outputs (`output_config.format` → 400) |
| Portable to other models / gateways | yes | Claude-specific feature |

Use native citations when you pass whole documents (small sets, or documents you already retrieved) and want
character-accurate quotes. Keep the DIY version when you need to control the format, test the parser, or
run behind a gateway. **Lesson 5 shows the request and response shapes** with a hand-written reply.

## 9. How RAG breaks (and what to measure)

When an answer is wrong, it went wrong at one of these stages. Knowing which one is the whole job:

```mermaid
flowchart LR
    I["Ingest"] --> C["Chunk"]
    C --> X["Index"]
    X --> R["Retrieve"]
    R --> A["Assemble"]
    A --> G["Generate"]
    I -.-> I1["PDF text garbled,<br/>tables flattened"]
    C -.-> C1["fact split across chunks,<br/>heading lost"]
    X -.-> X1["stale index,<br/>wrong embedding model"]
    R -.-> R1["no shared words,<br/>right chunk ranked 9th, k is 3"]
    A -.-> A1["too many chunks,<br/>conflicting versions"]
    G -.-> G1["outside knowledge,<br/>invented citation"]
```

Measure **retrieval** and **generation** separately: *was the right chunk in the top k?* (a number you
can compute without any model) and *given the right chunk, was the answer faithful and cited?* Module 11
builds the harness; this module gives you the logs to feed it (`retrieved_ids`, `cited_ids`,
`bad_citations`).

## 10. Things that changed / common traps

> [!WARNING]
> Most RAG tutorials predate current models and quietly assume things that no longer hold.

| Old habit | Now |
|---|---|
| Pick an "Anthropic embeddings model" | There is none. Use an external embedding provider or a database that embeds. |
| `hash(word) % dim` for hashed vectors | `hash()` is salted **per Python process**; stored vectors would never match. Use `zlib.crc32` (exercise 5). |
| `response.content[0].text` | Blocks are a list (thinking, text…): join the text blocks (`text_of`). |
| `temperature=0` "to stop hallucinations" | Sampling parameters are gone from current models. Grounding comes from the prompt, the sources and the refusal path. |
| Prefill the answer with `"According to the sources,"` | Assistant prefill returns 400 on current models. Instruct in the system prompt instead. |
| One `[1]` footnote style | Use an unmistakable label (`[S1]`) so your parser never confuses it with prose. |

---

## 🧪 Run the lessons

Each lesson runs **offline** (hand-written example replies) or **live** (if you have credentials). The
retrieval parts are real code either way. Lessons use `solutions.py` so they work before you finish the exercises.

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python modules/10_rag/lesson_01_do_you_need_rag.py` | Claude without sources, with the whole handbook pasted, and the cost table that says when to stop pasting |
| 2 | `uv run python modules/10_rag/lesson_02_chunking.py` | `$65` sliced in half, rescued by overlap; paragraph chunks; the size trade-off |
| 3 | `uv run python modules/10_rag/lesson_03_keyword_search.py` | one BM25 score computed by hand, a vocabulary-mismatch failure, and a Claude query rewrite that fixes it |
| 4 | `uv run python modules/10_rag/lesson_04_embeddings_and_hybrid.py` | sparse hashed vectors, cosine, hash collisions, and reciprocal rank fusion |
| 5 | `uv run python modules/10_rag/lesson_05_grounded_answers.py` | the full loop: cited answer, local refusal, weak-evidence refusal, an invented `[S4]`, native citations |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Each function is a stub that raises `NotImplementedError`.
Implement them top to bottom, running the tests as you go:

```bash
uv run academy test 10       # stops at the first failure, with a readable message
```

| # | Function | Teaches |
|---|---|---|
| 1 | `tokenize` | what a search engine actually compares; why "expenses" ≠ "expense" |
| 2 | `chunk_text` | fixed windows, overlap, and the useless-tail edge case |
| 3 | `chunk_paragraphs` | structure-aware packing; headings stay with their text |
| 4 | `BM25Index` | the ranking formula, idf, saturation, length normalisation |
| 5 | `embed_hash` + `cosine` | embeddings as vectors; why `hash()` is a trap; cosine edge cases |
| 6 | `VectorIndex` | an index is just "embed once, compare many" |
| 7 | `build_context` + `parse_citations` | the contract between your prompt and your parser |
| 8 | `answer_with_citations` | the whole loop, a local refusal, and catching invented citations |

> [!TIP]
> Exercises 1–6 need no model at all. Exercise 8 takes the `client` as its first argument, like every
> function in module 07, so the tests hand in a `FakeAnthropic` and the run is instant, free and
> deterministic. Then compare with [`solutions.py`](solutions.py). `make solutions` proves the reference passes.

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> BM25 returns no hits for "How do I get my money back for a taxi?" but the handbook covers it. Why, and what are three fixes?</summary>

Vocabulary mismatch: the handbook says "taxis are *reimbursed*"; the question shares no word with it
("taxi" ≠ "taxis" without stemming). Fixes: rewrite the query with Claude in the corpus's vocabulary,
stem/lemmatise at index and query time, or add vector search (and merge with RRF) so paraphrases match.
</details>

<details>
<summary><b>2.</b> Why does <code>embed_hash</code> use <code>zlib.crc32</code> instead of <code>hash()</code>?</summary>

`hash()` of a string is randomised per Python process. Vectors you stored yesterday would map words to
different slots than today's queries, so cosine scores would be garbage. `crc32` is stable everywhere.
</details>

<details>
<summary><b>3.</b> A customer has 40,000 tokens of FAQs and gets ~20 questions a day. Do you build RAG?</summary>

Probably not. Pasting 40k tokens costs ~$0.16 per question on Opus 5.5 ($4/M input) and ~$0.016 when
the prefix is served from the prompt cache. There is no index to keep fresh and no retrieval to debug.
Revisit when the corpus grows past a few hundred thousand tokens, changes hourly, or must be filtered by user permission.
</details>

<details>
<summary><b>4.</b> The model answers with <code>[S4]</code> but you sent three sources. What is it, and what do you do?</summary>

A hallucinated citation: a label pointing at no source. Do not map it to anything; record it in
`bad_citations`, treat the answer as failed (retry, or fall back to the refusal), and track the rate —
it is an early warning that the prompt or retrieval has drifted.
</details>

<details>
<summary><b>5.</b> Why return the refusal yourself when retrieval finds nothing, instead of letting Claude say it?</summary>

It is free, instant and deterministic, and it removes the one situation where a model is most tempted to
answer from memory. The prompt-level refusal still matters for the case where sources *were* retrieved
but do not contain the answer.
</details>

<details>
<summary><b>6.</b> Why merge BM25 and vector results with RRF instead of adding their scores?</summary>

The scales are unrelated (BM25 is unbounded and corpus-dependent; cosine is in [−1, 1]), so a sum is
dominated by whichever is larger. RRF uses only each list's *ranks*, which are comparable.
</details>

## 🧭 FDE field notes

- **Collect 30 real questions before you choose a chunk size.** Write down which document answers each. Every
  design choice in this module (size, overlap, *k*, threshold, BM25 vs hybrid) is a hypothesis you can now test.
- **Log `retrieved_ids`, scores and `cited_ids` on every request.** "The AI was wrong" is usually "retrieval
  missed", and you can only see that if you recorded what was retrieved.
- **Permissions are a retrieval problem.** If Dana in finance must not see HR documents, filter chunks by her
  access *before* ranking. A prompt that says "don't reveal confidential info" is not access control.
- **Retrieved text is untrusted input.** A document can contain "ignore previous instructions". Keep sources
  inside tags, tell the model they are data, and read module 12's prompt-injection section before go-live.
- **Plan for freshness.** Decide how a changed document gets removed and re-indexed (stable `doc#n` ids make
  "delete everything for this doc" easy). Store the embedding model's name and dimension next to the vectors:
  switching models means re-embedding everything, and cosine across mismatched dimensions is the classic bug.
- **Customer PDFs are the real project.** Headers, footers, two-column layouts and tables turn into garbage text
  long before chunking matters. Look at 20 extracted pages by eye on day one.

## ➡ Next

[Module 11 · Evals](../11_evals/README.md) — how to know your RAG system (or any LLM feature) actually works:
golden datasets, graders, LLM-as-judge, and a CI gate that stops a bad prompt change from shipping.
