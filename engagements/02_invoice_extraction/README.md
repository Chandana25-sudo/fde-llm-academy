# Engagement 02 · Invoice extraction pipeline

> ⬅ **Previous step:** [Engagement 01 · Support-ticket triage copilot](../01_support_triage/README.md) — you classified text and defended a pipeline against hostile input. This time the input is a *document*, the output is **money**, and "pretty good" is not good enough.
>
> **Phase:** capstone  ·  **Time:** ~8 h  ·  **Needs:** modules 02 (Pydantic), 08, 11 and 12 (engagement 01 helps)  ·  **API key:** not required (offline mode)
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline. ✅ The tests are your progress bar. 🧑‍💼 You play the Forward Deployed Engineer.

## 🎯 By the end of this engagement you can

- turn a customer's kickoff email into discovery notes and success metrics that name the **costly mistake**
- extract messy OCR text (several layouts, languages and number formats) into a validated `Invoice` with `client.messages.parse`
- do all money arithmetic in `Decimal`, and **reconcile** line items against subtotal, tax and total
- decide in code which invoices go straight through and which wait in a **human-review queue**, with reasons
- evaluate **field by field** (exact, numeric within a cent, fuzzy) and measure the *silent errors* that nothing else catches
- answer "what will 100,000 invoices a month cost?" with a model-by-model table and a clear list of levers
- recognise why the review rate, not the token price, decides the economics

> [!NOTE]
> **Why an FDE cares:** document extraction is the most common first project a customer brings you,
> and the one where the demo lies the most. A model that reads ten invoices perfectly will, at a
> hundred thousand a month, misread a digit often enough to pay somebody the wrong amount. Your job
> is not the extraction. It is the **system around it**: the checks that catch what can be caught,
> the queue that gives people the rest, and the numbers that tell the customer honestly how much of
> the risk is left.

---

## How this engagement works

You are the FDE. The customer is **Cedarwood Shared Services**, the accounts-payable factory of a
fictional group of companies. You read their email, interview them, agree a scope, then **build the
pipeline in six stages**. Each stage ends with tests you can run (the offline fake-client style of
module 07) and the engagement ends with a results memo for the customer.

| Stage | You do | Exercises | Lesson | ~Time |
|---|---|---|---|---|
| **A** | Read the kickoff, discovery notes, scope, timeline and architecture (this page) | none | — | 1 h |
| **1** Money | Parse amounts in every notation; reconcile the sums in `Decimal` | 1–2 | `lesson_01` | 1.5 h |
| **2** Extract | Structured output with `messages.parse`, a retry, an escaped document | 3 | `lesson_02` | 1 h |
| **3** Trust | Review reasons and a human-review queue | 4–5 | `lesson_03` | 1.5 h |
| **4** Measure | Field-level evaluation, with the right comparison per field | 6–8 | `lesson_04` | 1.5 h |
| **5** Price | The 100k-invoices-a-month estimate | 9 | `lesson_04` | 0.5 h |
| **6** Ship | One function: extract, check, accept or queue; the results memo | 10 | `lesson_03` | 1 h |

The engagement is **self-contained**: it does not import any module. Everything it needs beyond the
exercises (the `Invoice` schema, the extraction prompt, a price table, the table of how each field is
compared, ten sample invoices and an offline stand-in model) is given complete in
[`invoice_kit.py`](invoice_kit.py) and [`data/`](data/). If a step feels rusty, these are the refreshers:

| If you need a refresher on | Read |
|---|---|
| Pydantic models, validation, `Decimal` and dataclasses | [Module 02 · Types & Pydantic](../../modules/02_types_and_pydantic/README.md) |
| structured outputs, prompt layout, XML tags | [Module 08 · Prompting & structured output](../../modules/08_prompting_and_structured_output/README.md) |
| datasets, graders, field-level metrics | [Module 11 · Evals](../../modules/11_evals/README.md) |
| cost, caching, batch, prompt injection | [Module 12 · Production LLM engineering](../../modules/12_production_llm/README.md) |
| the FDE role, scoping, handoff | [FDE track](../../fde/README.md) |

> [!TIP]
> **Practice before you read.** Cover the discovery notes in A2 and write down the ten questions you
> would ask Priya on the first call. Then compare. The method is in
> [Discovery & scoping](../../fde/04-discovery-and-scoping.md) and the call template is
> [`discovery-call-notes.md`](../../fde/templates/discovery-call-notes.md).

---

# Part A · The engagement

## A1. The kickoff email

> **From:** Priya Raman, Head of Accounts Payable, Cedarwood Shared Services
> **To:** you
> **Subject:** Can a model key our invoices?
>
> Hi,
>
> We process about **100,000 supplier invoices a month** (closer to 140,000 at quarter end) with 42
> clerks across two sites. A clerk opens each invoice, types the header (vendor, number, dates,
> currency, PO, totals) and the lines into our ERP staging screen, and it takes about **4 minutes per
> invoice**. Month end is a scramble and errors creep in.
>
> Our OCR service already turns scans and PDFs into text. What I would love is something that reads
> that text and **fills in the staging screen**, so a clerk only has to look at the ones that need it.
>
> The things I will not compromise on: **a wrong total that gets paid is far worse than a slow
> invoice.** Nothing posts to the ERP without being checked. Our auditors, led by Amara Nwosu in
> Internal Audit, must see who corrected what. And suppliers send us all sorts of things, so I do not
> want text inside an invoice to be able to tell your system what to do.
>
> I can share ten sample invoices our best clerk keyed by hand, the awkward ones on purpose. Ideally
> model cost stays around **a cent per invoice**. We would like a pilot at one site (about 18,000
> invoices a month) in **four weeks**.
>
> What do you need from us, and how will I know it works?
>
> Priya

> [!IMPORTANT]
> Underline every number, every "will not compromise" and every verb, as in engagement 01. Here the
> sentence that matters most is the first one in the second paragraph: it tells you which mistake is
> expensive, and therefore what you will measure.

## A2. Discovery notes

After calls with Priya, with Hugo Lindqvist (Finance Systems, owns the ERP staging table) and with
Amara (Internal Audit):

| Topic | What we learned | So what for the build |
|---|---|---|
| Volume | ~100k invoices a month, peak 140k; ~3,000 vendors, the top 200 are 55 % of volume | one prompt for all vendors first; vendor-specific rules only where the eval demands them |
| Layouts and languages | US, UK, German, Czech; scans, two-page invoices, credit notes | number and date formats are the main risk: test them on purpose |
| Today's cost | 4 min of clerk time per invoice, about 3 % keying errors found at payment | the baseline for "better": speed **and** accuracy |
| What hurts | wrong totals, wrong invoice numbers (duplicate payments) | arithmetic reconciliation, plus an eval on the invoice number |
| Data we get | 10 sample invoices (text) with a hand-keyed answer for each | demo set only: ask for 500+ real ones |
| Trust boundary | invoice text comes from outside the company | escape it, fence it, never act on it |
| Integration | a staging table; Hugo's team posts from it. Payment runs stay in the ERP | deliver a **pure function** and a review queue; Hugo wires it in |
| Audit | every correction needs the person's name and the reason | `reasons` on every queued item, `reviewer` required to resolve |
| Unknowns | currency conversion for thresholds; who maintains the "high value" limit | goes in the risk register ([template](../../fde/templates/risk-register.md)) |

> [!WARNING]
> **Ten documents cannot measure 99 %.** One document is 10 points on the document score. They are a
> *demo* set, good for finding bugs and traps, useless for promising numbers. A good FDE says so on the
> second call and asks for 500+ real invoices **hand-keyed by two people**, because where the two
> clerks disagree, no model can be "right".

## A3. The one-page scope

(Template: [`one-page-scope.md`](../../fde/templates/one-page-scope.md).)

**Problem.** Keying 100,000 invoices a month costs about 6,700 clerk-hours, delays month end and lets
about 3 % errors reach payment.

**In scope.** From the OCR text of each invoice: header fields, line items, a validated record, an
arithmetic check, a list of **reasons** when a person must look, a review queue, a field-level eval
against the hand-keyed set, a cost estimate at full volume, and a results memo.

**Out of scope.** OCR itself. Posting to the ERP, approving or paying anything. Duplicate-invoice
detection across vendors. Currency conversion (flagged, not solved). Handwritten originals.

**Success metrics.**

| Metric | Target | Measured by |
|---|---|---|
| `total`, `subtotal`, `tax` accuracy | ≥ 99 % (within one cent) | field-level eval, exercise 8 |
| `invoice_number` and dates | ≥ 98 % (exact) | same |
| **Silent errors**: wrong **and** auto-accepted | ≤ 0.5 % of accepted invoices | gold set plus a weekly 2 % sample audit |
| Straight-through rate | ≥ 50 % in week one, ≥ 70 % by the end of the pilot | `ReviewQueue.stats()` |
| Handling time | 4 min → ≤ 1.5 min blended | AP telemetry |
| Model cost | ≤ $0.01 per invoice | `estimate_cost`, then real `usage` |
| Corrections without a name or a reason | 0 | the queue refuses them |

**Assumptions and risks.** Real invoices are longer than the samples (budget two pages). OCR quality
varies by site. Per-vendor drift: a vendor changes its template and the accuracy drops quietly.
Labels are one clerk's judgement.

## A4. The timeline

```mermaid
gantt
    title Cedarwood invoice pipeline: four weeks to a pilot
    dateFormat  YYYY-MM-DD
    axisFormat  %b %d
    section Discover
    Kickoff, discovery with AP, ERP, audit :a1, 2027-02-08, 3d
    Scope signed off                       :milestone, m1, 2027-02-11, 0d
    section Build
    Sample data, number and date formats   :b1, 2027-02-11, 3d
    Extraction and arithmetic checks       :b2, after b1, 4d
    Review queue and field-level eval      :b3, after b2, 4d
    section Ship
    Cost model, shadow mode on one site    :c1, after b3, 5d
    Results memo, runbook and handoff      :c2, after c1, 3d
    Pilot starts                           :milestone, m2, after c2, 0d
```

The **shadow mode** step again carries the learning: the pipeline reads live invoices while clerks
keep keying as usual, and you compare the two. Every disagreement is either a model error, a clerk
error, or a layout you had not seen. Count each kind.

## A5. The architecture

![The invoice pipeline, end to end](assets/e02-pipeline.svg)

1. The OCR text is **escaped** and wrapped in `<invoice>` tags: data to read, never instructions.
2. Claude answers in a schema. Every amount comes back as a **string**; nothing is trusted yet.
3. Lines against subtotal, tax and total, in `Decimal`. Floats never touch money.
4. The checks produce short issue codes, not opinions.
5. Nothing doubtful: the invoice goes straight through.
6. Anything doubtful waits for a person, with the reasons attached.
7. The reviewer opens the worst invoice first.
8. A correction signed with a name. A pending invoice can never ship.

The decisions `process_document` makes, as a flowchart (this is exercise 10):

```mermaid
flowchart TD
    A["doc_id and OCR text"] --> B{"already in the queue?"}
    B -->|"yes"| C["ValueError<br/>no API call, never pay twice"]
    B -->|"no"| D["extract_invoice"]
    D -->|"ExtractionError"| E["queue: pending<br/>reason: extraction_failed"]
    D --> F["reconcile in Decimal"]
    F --> G["review_reasons"]
    G -->|"no reasons"| H["queue: auto_accepted<br/>result: accepted"]
    G -->|"reasons"| I["queue: pending<br/>result: review"]
    I --> J["a person resolves it"]
    J --> K["final_invoice is released"]
    H --> K
```

---

# Part B · The build

Run the tests as you go. They stop at the first failure with a message that tells you what to fix:

```bash
uv run pytest engagements/02_invoice_extraction -x -q
```

> [!NOTE]
> The `academy test N` shortcut covers modules only. Engagements run with plain `pytest`, as above.

## Stage 1 · Money you can trust (exercises 1–2)

Read the ten documents first ([`data/invoices/`](data/invoices/)); lesson 1 prints three of them.
Each one is there for a reason:

| Document | What it teaches |
|---|---|
| `inv_01` Fernwood (US) | the clean baseline: `MM/DD/YYYY`, PO, 8.25 % tax |
| `inv_02` Kestrel (DE) | `02.03.2026` is the **2nd of March**; German labels |
| `inv_03` Lumen (UK) | OCR noise everywhere: `PR1NT & C0.`, `2l/O2/2026`, `361.8O` |
| `inv_04` Brightmoor | a **negative line** (discount), tax exempt, no due date |
| `inv_05` Quill (legal) | two totals: *"Total this invoice"* is the answer, *"Balance due"* is a trap |
| `inv_06` Tamarind | the **vendor's own arithmetic is wrong**: lines add to 3,450, the printed subtotal says 3,350 |
| `inv_07` Marlow | two pages and a page break; subtotal and tax at the very end |
| `inv_08` Ostrava (CZ) | Czech labels, `12 000,00 Kč`, `5. 3. 2026` |
| `inv_09` Hartley | a scrappy note: no invoice number, no currency |
| `inv_10` Fernwood | a **credit note**: every amount negative, in parentheses |

The schema is plain Pydantic, and `invoice_kit.py` gives it to you complete:

```mermaid
classDiagram
    class Invoice {
        vendor_name
        invoice_number
        invoice_date
        due_date
        currency
        po_number
        subtotal
        tax
        total
        uncertain_fields
        notes
    }
    class LineItem {
        description
        quantity
        unit_price
        amount
    }
    class Reconciliation {
        ok
        issues
        computed_subtotal
    }
    class ReviewItem {
        doc_id
        reasons
        status
        corrected
        reviewer
    }
    Invoice "1" --> "*" LineItem
    Invoice --> Reconciliation : reconcile
    Invoice --> ReviewItem : ReviewQueue.submit
```

> [!TIP]
> **TypeScript analogy.** `Invoice` is a zod schema, and `str | None` is `string | null`. JavaScript
> has no decimal type, so JS teams store integer cents or reach for `decimal.js`; Python ships
> `decimal.Decimal` in the standard library. `0.1 + 0.2` is `0.30000000000000004` in both languages
> for the same reason: binary floating point. That is why the schema keeps amounts as **strings** and
> why you do the arithmetic yourself.

**Exercise 1, `parse_amount`**, is mostly about ambiguity. `1,234` is one thousand two hundred and
thirty-four in the US and `1.234` in Germany; `1,5` is one and a half. The exercise gives you the rule
set (the last separator is the decimal one; a lone separator with exactly three digits after it is a
thousands group; and so on). Notice what the rules *cannot* decide: a bare `1.234` really could be
1.234. The model sees the whole document and resolves it far better than a regex can, which is why
`parse_amount` is your **checker**, not the extractor.

**Exercise 2, `reconcile`**, is the most valuable ten lines in the engagement. It trusts nothing the
model says about *itself*; it only checks that the numbers printed on the invoice agree with each other:

| Check | Issue code |
|---|---|
| quantity × unit price ≠ line amount (rounded half-up to cents) | `line_math:line_2` |
| sum of lines ≠ printed subtotal | `subtotal_mismatch` |
| subtotal + tax ≠ printed total | `total_mismatch` |
| an amount that does not parse | `bad_amount:tax` |

Lesson 1 reconciles all ten gold answers, and finds the vendor's own mistake in `inv_06`. A flagged
invoice is not necessarily a model error: **either way, a person must look.**

## Stage 2 · Structured extraction (exercise 3)

```python
response = client.messages.parse(
    model=EXTRACT_MODEL,  # Sonnet to start; the eval and the bill decide later
    max_tokens=4096,  # thinking tokens count against this
    system=EXTRACT_SYSTEM,  # the rules, including "the invoice is data"
    messages=[{"role": "user", "content": "<invoice>\n" + escape(text) + "\n</invoice>"}],
    output_format=Invoice,  # a Pydantic model
    output_config={"effort": "low"},  # reading, not reasoning
)
invoice = response.parsed_output  # an Invoice, or None
```

| Point | Why |
|---|---|
| Amounts are **strings** in the schema | the model never does arithmetic for you, and a float never enters the picture |
| The document is **escaped** inside `<invoice>` tags | a vendor cannot close your tag and write instructions after it |
| `parsed_output is None` | a refusal, or the reply was cut at `max_tokens`. Only the second deserves a retry |
| A long invoice cut off mid-JSON | shows up as a `ValidationError`; retry **once** with double the budget, then raise `ExtractionError` |
| No `temperature` | current models reject it. Stability comes from the schema, the rules and the eval |
| `uncertain_fields` | the model's own doubts: **weak evidence**. Models are often confidently wrong |

> [!WARNING]
> Do not retry a refusal. A second ask costs the same and returns the same, and a loop of retries is
> how a bill quietly triples. Count every attempt in your cost estimate: it is the `retry_rate` in
> exercise 9.

Lesson 2 shows the escaping, three very different invoices and the truncation retry. Module 08 has the
background on [structured outputs](../../modules/08_prompting_and_structured_output/README.md).

## Stage 3 · Trust, but verify (exercises 4–5)

![Which check catches which mistake](assets/e02-what-catches-what.svg)

Arithmetic is powerful and blind. This stage turns the picture above into code:

| Reason | Meaning |
|---|---|
| `missing:<field>` | a required field is empty (vendor, number, date, currency, total) |
| `model_uncertain:<field>` | the model doubted a **critical** field (weak evidence, but cheap to honour) |
| `arith:<issue>` | the sums disagree |
| `invalid_date:<field>`, `due_before_invoice` | an impossible date |
| `no_line_items` | nothing to post |
| `high_value` | at or above the threshold, for a second pair of eyes whatever the model said |

![One doubtful invoice, from upload to ledger](assets/e02-review-loop.svg)

1. The document goes in as data, escaped and fenced.
2. The reply is validated against the schema; amounts are strings.
3. Lines add up to 4,813.40, but the model says the total is 6,013.40: `arith:total_mismatch`.
4. The invoice waits, with the reason codes a reviewer needs.
5. The reviewer opens the invoice with the most reasons.
6. She sees the *Balance due* trap, fixes the total and signs with her name.
7. Only now may downstream systems read it. A pending invoice raises an error.

> [!IMPORTANT]
> **The queue is a product, not a list.** Worst first (most reasons), a name on every correction,
> `final_invoice()` that **refuses** to release anything still pending, and a `stats()` that reports the
> straight-through rate. Those four details are what Amara's audit will test.

Look at what lesson 3 shows: the stand-in model makes four mistakes, and the pipeline **catches only
two**. A wrong total shows up in the sums. A day and month swapped, or a letter `O` in an invoice number,
looks perfectly valid. Those slip through as "accepted". Which brings us to measuring.

## Stage 4 · Field-level evaluation (exercises 6–8)

![Each field judged its own way](assets/e02-field-compare.svg)

An exact match on the vendor name punishes `Acme Inc.` vs `ACME INC` for nothing; a fuzzy match on the
invoice number would accept the **wrong invoice**. So each field has its own comparison, set in
`FIELD_KINDS`:

| Kind | Fields | Rule |
|---|---|---|
| exact | invoice number, dates, currency, PO | equal after trimming. `INV-1O01` is not `INV-1001` |
| numeric | subtotal, tax, total | same value within one cent: `1500` = `1,500.00` = `1.500,00` |
| fuzzy | vendor name | similarity ≥ 0.9 after removing case, punctuation and suffixes like `GmbH` |

Line items are matched too, greedily: the same amount and a roughly similar description. Precision and
recall are summed over **all** documents (a micro-average), so a long invoice counts for more than a
short one, as it does in the customer's workload.

> [!IMPORTANT]
> **Report the fields separately, and report the silent errors.** "97 % accurate" tells Priya nothing.
> "Totals 99.4 %, invoice numbers 96 %, and 0.3 % of the invoices we accept automatically are wrong"
> tells her what to expect and where to look. Lesson 4 computes that last number: the share of
> *automatically accepted* invoices that are still wrong. A cheaper model that loses two points but sends
> a credit note through as an invoice has a bad silent-error rate that no field average shows.

Three traps the exercises make you hit on purpose:

| Trap | Where |
|---|---|
| a missing prediction must count as wrong in **every** field (survivorship bias) | exercise 8 |
| one predicted line must not match two identical gold lines | exercise 8 |
| "both missing" is a **correct** prediction, "one missing" is not | exercise 7 |

More in [module 11 · Evals](../../modules/11_evals/README.md); the template for your own plan is
[`eval-plan.md`](../../fde/templates/eval-plan.md).

## Stage 5 · What will it cost? (exercise 9)

![Cost levers for 100,000 invoices a month](assets/e02-cost-levers.svg)

Priya asked for "a cent per invoice". Real invoices are longer than the samples: assume **two pages**,
about 1,800 tokens in (including the roughly 500-token prompt) and 450 out. With `estimate_cost`:

| Model | Per invoice | Per month | Batch API | Batch, 3 % retries |
|---|---|---|---|---|
| Haiku | $0.0004 | **$41** | $20 | $21 |
| Sonnet | $0.0081 | **$810** | $405 | $417 |
| Opus | $0.0162 | **$1,620** | $810 | $834 |

Sonnet fits "a cent per invoice"; Opus does not. But look at the comparison that matters. Assume a
reviewed invoice takes 2 minutes of a $30-an-hour clerk (ask Priya for the real figures):

| | Share of invoices a person reviews | Review labour per month |
|---|---|---|
| Optimistic | 10 % | $10,000 |
| Realistic for a pilot | 25 % | $25,000 |
| Today, with no pipeline | 100 % (and 4 minutes each) | $200,000 |

> [!IMPORTANT]
> The model bill is **hundreds of times smaller than the labour bill**. Going from Sonnet to Haiku saves
> about $770 a month; cutting the review rate by five points saves $5,000. So a cheaper model is worth it
> only if the field-level eval and the silent-error rate stay where they were, and the honest answer to
> "which model?" is "the one whose *review rate and silent errors* you can defend". That is a table you
> now know how to build.

The levers, from cheapest to try to biggest:

1. **Send only what the model needs**: strip page headers and boilerplate before the call.
2. **Cache a long, stable prefix** (cache reads cost about a tenth). Only worth it when the shared prompt
   and examples are long enough to be cacheable: see [module 12](../../modules/12_production_llm/README.md).
3. **Batch the non-urgent invoices**: half price, and month-end processing can wait a few hours.
4. **A cheaper model once the eval agrees.**
5. **Fewer invoices a person must touch**: better prompts, better rules, vendor-specific fixes for the
   top 200 vendors.

Say the assumptions out loud: the table is only as good as the token counts. Replace them with the
average of the real `response.usage` from shadow mode.

## Stage 6 · Ship it (exercise 10)

`process_document(client, doc_id, text, queue)` is the product in one function: no web framework, a
document in, a `ProcessResult` out. The flowchart in A5 is its logic, and this is how a service would
call it (not part of the exercises):

```mermaid
sequenceDiagram
    participant O as OCR service
    participant S as Pipeline
    participant C as Claude
    participant Q as Review queue
    participant E as ERP staging
    O->>S: doc_id and text
    S->>S: already seen? stop
    S->>C: extract (escaped, in invoice tags)
    C-->>S: Invoice
    S->>S: reconcile and review reasons
    alt no reasons
        S->>Q: submit, auto accepted
        S-->>E: final invoice
    else reasons
        S->>Q: submit, pending
        Q-->>E: released after a person signs
    end
```

Three behaviours to be proud of, all tested:

- **Fail safe, not silent.** If extraction fails twice, the document is *queued* as `extraction_failed`
  with cost 0.0. It is never dropped and never guessed.
- **Never pay twice.** A `doc_id` already in the queue raises before any API call. The OCR service retries;
  your wallet must not.
- **An API outage is not a bad invoice.** Network and server errors propagate and the document is *not*
  queued, so the caller can retry it cleanly.

### The deliverable: a results memo

The last thing you send Priya is one page. Keep it this plain:

```markdown
# Results: invoice extraction pilot (sample set)

**Bottom line.** On the 10 sample invoices the pipeline accepted N automatically and queued M; K of the
accepted ones were still wrong (list them). We cannot promise 99 % from 10 documents. We propose a
500-invoice set, hand-keyed by two clerks.

| Field | Accuracy | Notes |
|---|---|---|
| total | | |
| invoice number | | |

**What the checks caught.** (arithmetic, missing fields, dates)
**What nothing caught.** (silent errors, and what we propose to do about each)
**Cost at 100,000 invoices a month.** (table, with the assumptions)
**Decisions we need from you.** (high-value limit and currency, who owns the gold set, shadow-mode site)
```

Also useful on a real project: a weekly [status update](../../fde/templates/status-update.md), a
[runbook](../../fde/templates/runbook.md) and the [handoff checklist](../../fde/templates/handoff-checklist.md);
the method is in [Handoff & enablement](../../fde/08-handoff-and-enablement.md).

### The engagement journal: decisions to write down

1. **Discovery.** Which sentence in the kickoff email told you what to measure?
2. **Scope.** What did you leave out (OCR, posting, conversion) and how did you say it?
3. **Formats.** Which notation fooled you first: dates, thousands separators, or credit notes?
4. **Checks.** Which mistake does arithmetic catch, and which does it miss? What would you add for the second?
5. **Eval.** Why separate fields, and why is the silent-error rate the headline?
6. **Model.** Sonnet or Haiku, and what evidence would make you change your mind?
7. **Cost.** Your per-invoice number, the review-labour number next to it, and the first lever you would pull.
8. **Rollout.** Shadow mode on which site, what would make you stop?

---

## Things that changed / common traps

> [!WARNING]
> Document-extraction tutorials are full of habits that fail on current models or in production.

| Old habit | Now |
|---|---|
| "Reply only with JSON" and `json.loads` | `messages.parse(output_format=Model)` returns a validated object |
| `float` for money | `Decimal`, built from strings. `Decimal(0.1)` from a float is the bug |
| `round(x, 2)` | banker's rounding rounds `0.125` to `0.12`; use `ROUND_HALF_UP` for cents |
| trusting the model's confidence | it is weak evidence; verify with arithmetic and rules |
| asking the model to check its own total | recompute it in code |
| one accuracy number | per field, with the silent-error rate next to it |
| retrying every failure | retry truncation once; never a refusal; let the SDK retry transport errors |
| `temperature=0` for repeatable output | removed from current models; use a schema, rules and an eval |
| exact string match on names | fuzzy for names, exact for identifiers |

---

## 🧪 Run the lessons

The lessons are **reference demos**: they run the finished functions from `solutions.py`, so you can
see the target behaviour (try the exercises first, then compare). Offline they replay a scripted
stand-in model that is deliberately imperfect; live (see `docs/api-access.md`) they call the real API.

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python engagements/02_invoice_extraction/lesson_01_documents.py` | three messy invoices, every notation, the reconciliation table |
| 2 | `uv run python engagements/02_invoice_extraction/lesson_02_extract.py` | the escaped prompt, three extractions, the truncation retry |
| 3 | `uv run python engagements/02_invoice_extraction/lesson_03_review_queue.py` | ten invoices through the pipeline, what was caught and what was not |
| 4 | `uv run python engagements/02_invoice_extraction/lesson_04_eval_and_cost.py` | two models side by side, silent errors, the monthly bill |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Each function is a stub that raises `NotImplementedError`.
Implement them top to bottom:

```bash
uv run pytest engagements/02_invoice_extraction -x -q
```

| # | Function | Stage | Teaches |
|---|---|---|---|
| 1 | `parse_amount` | 1 | separators, symbols, negatives, OCR letters, exact `Decimal` |
| 2 | `reconcile` | 1 | line, subtotal and total checks; half-up rounding; issue codes |
| 3 | `extract_invoice` | 2 | `messages.parse`, escaping, one retry on truncation, no retry on refusal |
| 4 | `review_reasons` | 3 | deterministic checks beat model self-doubt |
| 5 | `ReviewQueue` | 3 | worst first, audit trail, never ship a pending invoice |
| 6 | `similarity` | 4 | normalising names before comparing them |
| 7 | `field_matches` | 4 | exact vs numeric vs fuzzy, and both-missing |
| 8 | `evaluate_extraction` | 4 | field accuracy, greedy line matching, micro-averages |
| 9 | `estimate_cost` | 5 | tokens to dollars, cache reads, batch, retries |
| 10 | `process_document` | 6 | the whole pipeline; fail safe; never pay twice |

> [!TIP]
> All the tests use `FakeAnthropic`, so they are instant and free. When you are done (or truly stuck),
> compare with [`solutions.py`](solutions.py). `ACADEMY_SOLUTIONS=1 uv run pytest
> engagements/02_invoice_extraction` proves the reference answers pass every test.

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> The model returns <code>total = "560.02"</code> for an invoice whose lines add up to 600.48 plus 49.54 tax. How does the pipeline notice, and what does it do?</summary>

`reconcile` computes 600.48 + 49.54 = 650.02 in `Decimal`, compares it with the extracted total and
reports `total_mismatch`. `review_reasons` turns that into `arith:total_mismatch`, `process_document`
queues the invoice as `review`, and a person fixes it. The model's own confidence never entered into it.
</details>

<details>
<summary><b>2.</b> The model returns <code>invoice_number = "MH-3OO77"</code> (letter O instead of zero). Which of your checks catches it?</summary>

None. The value is a valid string and the sums are unaffected. Only the **gold-set evaluation** (an exact
match on invoice numbers) finds it, and in production a sample audit of accepted invoices. This is the
silent-error class; the lesson is to measure it, then add a rule where one exists (a per-vendor number
pattern, a duplicate check).
</details>

<details>
<summary><b>3.</b> Why are amounts <code>str</code> in the schema instead of <code>float</code>?</summary>

Floats cannot represent most decimal fractions exactly (`0.1 + 0.2`), so sums drift and a comparison
that should be equal fails. As strings the amounts reach **your** code untouched, and you build
`Decimal` values from them. It also means the model is never asked to do arithmetic.
</details>

<details>
<summary><b>4.</b> Why does <code>extract_invoice</code> retry a truncated answer but not a refusal?</summary>

A truncated reply ran out of `max_tokens`: asking again with a bigger budget can succeed. A refusal is
a decision, and asking again costs the same and returns the same. Retrying it would only burn money (and
a retry storm is how a bill triples).
</details>

<details>
<summary><b>5.</b> A cheaper model scores 2 points lower on field accuracy. What else do you check before saying no?</summary>

The **silent-error rate** (wrong and auto-accepted), the **review rate** it produces, and *which* fields
lose accuracy. Two points lost on vendor names, caught by the review rules, may be fine; one credit
note read as an invoice, sailing through, is not. Then price the labour: a model that adds five points
of review rate costs far more than it saves in tokens.
</details>

<details>
<summary><b>6.</b> Priya asks "will it hit 99 %?" You have 10 gold invoices. What do you say?</summary>

That ten documents cannot tell 90 % from 99 %: one document is ten points. You can say what the pipeline
caught and missed on the sample, which traps it fell into, and what the eval will look like on 500
invoices hand-keyed by two clerks. Promise the **method and the metrics**, not the number.
</details>

## 🧭 FDE field notes

- **Name the expensive mistake in the first call.** "A wrong total that gets paid" decided the metrics,
  the queue and the audit trail. Customers rarely say it this plainly; ask "what is the worst thing
  that could happen?"
- **Do the arithmetic in code, always.** It is the cheapest, most reliable check you have and it never
  gets tired. Add every business rule the customer can state (dates, thresholds, vendor patterns) the same way.
- **Silent errors are the real risk.** Everything flagged gets a human. The danger is what looks fine.
  Put the sample audit in the runbook on day one.
- **Trace every disagreement in shadow mode to a cause**: model, clerk or new layout. Customers are
  often surprised that the clerk was wrong.
- **The reviewer's screen is part of your product.** Show the reasons, the source text and the
  extracted fields side by side. A slow review screen turns a 25 % review rate into a failure.
- **Own the cost conversation early**, and bring the labour number with the token number. It reframes
  the project from "cheap model vs good model" to "how many invoices does a person touch".

## ➡ Next

[Engagement 03 · Policy Q&A with citations](../03_policy_qa/README.md): retrieval over a policy
library, answers that cite their sources and are checked in code, and a clean "I don't know" when the
documents do not say.
