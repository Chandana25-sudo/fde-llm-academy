# 09 · Feedback to product

> **Time:** ~35 min  ·  **Pairs with:** [module 11 · evals](../modules/11_evals/README.md)  ·  **Templates:** [postmortem](templates/postmortem.md), [risk register](templates/risk-register.md)

## 🎯 After this you can

- tell the difference between a complaint, a bug report and a feature request, and write each one properly
- assemble an evidence pack: a minimal reproduction, request ids, impact and what you tried
- write a feature request that survives triage because it carries evidence, not opinions
- spot a pattern across several customers and present it as one product ask
- use eval results as evidence instead of anecdotes
- close the loop with the customer, even when the answer is "not now"

> [!NOTE]
> **Why it matters:** Acme's agents report that the assistant "sometimes ignores the category list".
> You tell the product team on a call. Two weeks later nothing has happened. The product engineer
> was not being lazy: "sometimes ignores" gives them nothing to reproduce, nothing to measure and no
> reason to rank it above forty other requests. Compare: "17 of 300 eval tickets return a category
> not in the schema; here is the smallest failing input and the request id". That one gets fixed
> this sprint. FDEs are the product team's eyes in the field, and the quality of what you send decides
> whether they can see anything.

---

## 1. Noise versus input

Product teams receive far more feedback than they can act on. Yours must be easy to act on.

| It is... | Example | What the product team can do with it |
|---|---|---|
| **A complaint** | "The model is unreliable." | nothing; there is no case |
| **A bug report** | "With this input and this setting, the output violates the documented schema." | reproduce, fix, add a test |
| **A feature request** | "We need to see why a field was extracted, per field." | weigh against other asks, design it |
| **A pattern** | "Five of eight customers hit this within the first month." | change the roadmap |

The skill is moving a thing **up this table**: from a feeling to a case to a pattern.

## 2. The loop

Watch what happens to field pain on its way to a product decision. It loops.

![Turning field pain into product change](assets/fde-feedback-loop.svg)

1. **Reproduce it.** Capture the request id, the smallest failing input and who is affected.
2. **Write it so a stranger can act:** expected, actual, steps, impact, and what you tried.
3. **File it where the product team actually looks,** and link every customer that hit it.
4. **Product triages** against other asks. You get a decision and a rough timeline, even if it is "no".
5. **Tell the customer the truth** and ship a workaround so they are not blocked waiting.
6. **Close the loop:** check the workaround worked, and note the pattern for the next customer.

## 3. A good bug report, side by side

The same problem, reported two ways.

**The bad one**

> Subject: Claude is bad at JSON
>
> Our extraction sometimes breaks. It worked last week. Customer is angry. Please fix ASAP.

**The good one**

> **Subject:** Structured output returns a field outside the enum under long inputs
>
> **Impact:** Globex invoice pipeline, about 6% of documents (18 of 300 in our eval) fail schema
> validation. Blocks go-live on 14 Dec. A manual review step is the workaround for now.
>
> **Expected:** `currency` is one of `USD`, `EUR`, `GBP`, as in the schema.
>
> **Actual:** `currency` is `"US Dollars"` on 18 inputs. All 18 are over 3,000 tokens; none of the
> 120 shorter ones fail.
>
> **Smallest reproduction:** attached `repro.py` (30 lines, fictional data, no key inside). Run it
> with the model id below; it fails on the 3rd of 5 attempts.
>
> **Environment:** model `claude-sonnet-5-5`, SDK version 2.17.0, structured outputs, no
> streaming. Request ids for three failures: `req_...a`, `req_...b`, `req_...c`.
>
> **What I tried:** shortened the prompt (no change), moved the schema into the system prompt (no
> change), added a retry with the validation error (fixes 15 of 18, costs 1.4x tokens).
>
> **Not sure:** whether this is a limit of the model on long inputs or a bug in how I send the
> schema. I would value your read.

What makes it work:

| Element | Why it helps |
|---|---|
| a specific title | the triager can route and de-duplicate it in ten seconds |
| numbers for impact | it can be ranked against other bugs |
| smallest reproduction | engineers can fail it themselves; no meeting needed |
| request ids | they can find the exact server-side events |
| what you tried | no one repeats your dead ends |
| honest uncertainty | invites help instead of defensiveness |

> [!WARNING]
> Strip customer data and secrets from every repro. Use fictional data that triggers the same
> behaviour. If you cannot reproduce it without real data, say so and ask what is allowed
> ([06](06-security-privacy-compliance.md)).

## 4. A feature request with evidence

A feature request answers four questions: **who is blocked, how often, what is the workaround,
and what would good look like?** Template:

```markdown
**Request:** one sentence, phrased as the outcome ("see which source passage supported each field").

**Who needs it:** which customers, which role, how many people.

**Evidence:**
- Customers: Acme (ticket triage), Globex (invoices), Initech (policy Q&A)
- Frequency: raised in 5 of 8 recent calls; 12 support questions in the last month
- Eval data: 9% of wrong answers cannot be diagnosed without seeing the supporting text

**What happens today (workaround and its cost):** engineers re-run the call by hand with logging;
about 20 minutes per investigation.

**Why now:** two security reviews are waiting on traceability.

**What good looks like:** an acceptance test written as an example ("given this input, I can see
the span that produced field X").

**What I am NOT asking for:** a full audit-trail product; a minimal version is enough.
```

Describe the problem and the success test, **not** the implementation. "Add a `source_span` field"
may be wrong; "I can see where each answer came from" leaves room for a better design.

## 5. Patterns across customers

One customer is an anecdote. Three is a theme. Keep a simple **field log**: a table you append to
after every call, with date, customer (a code name if sensitive), what happened, and a tag.

| Date | Customer | What happened | Tag |
|---|---|---|---|
| 03 Nov | Acme | agents want to see which ticket fields drove the category | explainability |
| 11 Nov | Globex | extraction fails validation on long documents | structured-output-long-input |
| 18 Nov | Initech | reviewers ask where in the policy each answer came from | explainability |
| 24 Nov | Acme | token cost spikes on very long threads | cost-long-input |

Cluster by **underlying need**, not by wording. Different customers describe one need three ways.

```mermaid
flowchart LR
    subgraph acme ["Acme"]
        A1["Why this category?"]
    end
    subgraph globex ["Globex"]
        G1["Which line item came from where?"]
        G2["Long invoices fail validation"]
    end
    subgraph initech ["Initech"]
        I1["Where in the policy is this from?"]
    end
    A1 --> T1["Theme: explainability<br/>per-answer evidence"]
    G1 --> T1
    I1 --> T1
    G2 --> T2["Theme: long-input reliability"]
    T1 --> P1["Product ask 1<br/>with 3 customers attached"]
    T2 --> P2["Product ask 2<br/>with repro and eval numbers"]
```

When you present a pattern, lead with the count and the cost of waiting:

> "Three of our four active customers asked for per-answer evidence this quarter. Two of them have
> security reviews waiting on it. Here is the one-page request, with each customer's exact words and
> the eval numbers."

## 6. Evals are the best evidence you have

"It feels worse" is an opinion. "It dropped from 90% to 84% on the same 300 cases after the model
change" is a fact the product team can verify. Module [11](../modules/11_evals/README.md) shows
how to build an eval set and a regression gate; in the field they pay off twice:

- **Customer-facing:** you know when a change hurts them before they do.
- **Product-facing:** your eval set is a ready-made reproduction suite. Share the failing cases
  (anonymised or fictional) and the scoring script.

Always include: dataset size, how it was labelled, the metric, the run-to-run variation, and the
exact configuration. A number without those is a rumour.

## 7. Close the loop

The fastest way to stop getting good feedback from you is for product to never answer. The fastest
way for a customer to lose faith is a promise that was never relayed.

| Situation | What you say to the customer |
|---|---|
| fix is coming | "Product confirmed this is a bug and it is scheduled; here is the workaround until then." |
| it is a "no" | "They will not build that this year. Here is what we can do instead, and what it costs." |
| no decision yet | "I have not had an answer. I will chase on Thursday and tell you either way." |
| it was your misunderstanding | "I was wrong about that: the feature exists, here is how to use it." |

Never promise a date you do not own. "Product says the target is next quarter, but it is not a
commitment" is accurate and survivable.

After an incident or a painful project, write the [postmortem](templates/postmortem.md) and send the
product-relevant parts upstream. Add anything that could bite the next customer to the
[risk register](templates/risk-register.md).

---

## ✅ Checkpoint

<details>
<summary><b>1.</b> "The model is unreliable." Turn that into the first three things you need to make it a bug report.</summary>

An exact input, the observed versus expected output, and a measure of how often it happens (for
example "18 of 300 eval cases"). A request id and the model/SDK versions come right after.
</details>

<details>
<summary><b>2.</b> Why describe the outcome in a feature request, not the implementation?</summary>

You see one customer's use; the product team sees the whole system. A stated outcome with a
test ("I can see the passage behind each answer") lets them find the best design. A prescribed
implementation may be wrong or expensive.
</details>

<details>
<summary><b>3.</b> How do you decide whether three customer complaints are one pattern?</summary>

Compare the underlying need, not the words. If all three would be satisfied by the same
capability, they are one theme. Tag every observation in your field log and group by need.
</details>

<details>
<summary><b>4.</b> The product team says "no". What is your next move with the customer?</summary>

Tell them promptly and plainly, explain the reason if you can, and offer a workaround or an
alternative with its cost. Record the decision so you do not re-argue it with the next customer.
</details>

## 🧭 Field notes

- **Capture the request id every time.** It costs nothing in the moment and is often the only way
  to investigate later.
- **Keep a field log from week one.** Your memory will not hold six months of calls.
- **Write feedback on Friday afternoon,** while the context is fresh and before the next customer
  eats your attention.
- **Be generous with credit.** Name the customer engineer who found the bug (inside your own
  organisation's channels). It gets more help next time.
- **Do not weaponise a customer.** "Acme will leave unless..." destroys trust unless it is true and
  the customer knows you said it.

## ➡ Next

[10 · Career and interviews](10-career-and-interviews.md): turn all of this into a story you can
tell, and a portfolio you can show.
