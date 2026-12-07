# Module 11 · Evals

> **Phase:** LLM  ·  **Time:** ~6 h  ·  **Needs:** modules 07–08 (API basics, prompting) and 05 (testing)  ·  **API key:** not required (offline mode)
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline against a simulated model. ✅ The tests are your progress bar.

## 🎯 By the end of this module you can

- explain why evals are to LLM work what unit tests are to code, and where the analogy breaks
- build a **golden dataset**: cases, labels, edge-case slices, a held-out split, and a leakage check
- pick the cheapest honest **grader**: exact, contains, numeric tolerance, JSON schema, LLM judge, pairwise
- compute **precision, recall, F1 and a confusion matrix**, and report them per slice
- put a **confidence interval** on a pass rate and say when a difference is just noise
- calibrate an **LLM judge** against human labels, and spot position and verbosity bias
- write a **regression gate** for CI, and track cost and latency next to accuracy
- run the loop: *change the prompt → run the eval → compare → keep or revert*

> [!NOTE]
> **Why an FDE cares:** every engagement hits the same Thursday. The customer says "it feels worse since
> your last change" and you have no way to say whether that is true. With an eval you answer in two
> minutes: *"Billing recall fell from 0.67 to 0.56 on the 14th, here are the three tickets that flipped,
> and CI would have blocked it."* Without one you are arguing from vibes. The eval is also what you hand
> over at the end: it is how the customer's team can keep changing the system after you leave.

---

## 1. Evals are the unit tests of LLM work

A unit test asks "does this function return 4 for `2 + 2`?" It is deterministic, so it passes or fails.
A model call is **probabilistic and fuzzy**: the same prompt can give different wording tomorrow, "correct"
is often a judgement call, and a prompt edit that fixes one case silently breaks another. An **eval** is
the same idea scaled up to cope with that: run the system on *many* known cases, score each output, and
look at the **aggregate**.

| | Unit test | Eval |
|---|---|---|
| Input | one hand-picked case | a golden dataset of dozens to thousands |
| Result | pass / fail | a rate (73%) with an interval, plus per-slice and per-class numbers |
| Failure means | a bug in the code | maybe a bug, maybe noise, maybe a case you disagree with: **read it** |
| Runs | on every commit, seconds | on every prompt/model change; minutes; costs a little money |
| Guards against | regressions in logic | regressions in **behaviour** (and cost, and latency) |

The whole discipline is one loop, and you will repeat it hundreds of times:

![The eval loop](assets/m11-eval-loop.svg)

1. **Change one thing** — a prompt edit, a model swap, a new retrieval step. Never three at once.
2. **Run** the changed system on the golden set.
3. …the *same* cases as last time: the data is the fixed point.
4. **Grade**: graders turn every output into numbers.
5. **Compare** each metric with the committed baseline, with a tolerance.
6. Nothing got worse beyond tolerance → **keep** it and commit the new baseline.
7. Something regressed → **revert**, or fix the rule that broke it.
8. Back to step 1, armed with the *failing cases* — read them, do not only watch the score.

> [!TIP]
> **TypeScript analogy.** Think `vitest` + snapshot tests + a coverage threshold in CI, except the
> assertions are statistical. `regression_gate` (exercise 8) is the "fail the build if coverage drops"
> check; the baseline file is the committed snapshot.

## 2. The golden dataset

The dataset matters more than any other part of the eval, and it is the part nobody checks. The module's
dataset is [`data/tickets.jsonl`](data/tickets.jsonl): 39 fictional Acme support tickets, each with a gold
label (`billing`, `bug`, `how_to`, `account`, `other`), tags for slices, and a `dev` / `holdout` split.

```mermaid
flowchart LR
    A["Real tickets<br/>from production logs"] --> B["Sample<br/>across labels and tags"]
    H["Hard cases you invented<br/>typos, other languages,<br/>two intents in one ticket"] --> B
    B --> C["Label with a domain expert<br/>and a written label guide"]
    C --> D["De-duplicate<br/>and check for leakage"]
    D --> E["Split"]
    E --> F["dev: iterate freely"]
    E --> G["holdout: look rarely,<br/>report once"]
    F --> I["Add every production failure<br/>as a new case"]
    I --> B
```

| Check | Why | Lesson 1 shows |
|---|---|---|
| **Class balance** and a *majority-class baseline* | "70% accurate" is meaningless if guessing the biggest label scores 28% | the label table and the dumb baseline |
| **Slices** (typos, short, non-English, multi-intent) | averages hide the one customer segment that is on fire | tag counts |
| **Held-out split** | once you tune on a case it stops measuring generalisation | dev 26 / holdout 13 |
| **Leakage** | a holdout ticket the prompt has already seen proves nothing | a near-duplicate pair found automatically |
| **Ambiguous cases tagged, not hidden** | if two experts disagree, the model cannot be "wrong" | the `ambiguous` tag |
| **Provenance of the labels** | gold labels written by a model reward *imitating that model*; never grade model B against model A's outputs | — (ask the customer where labels came from) |

Start with 30–50 cases you have actually read. Fifteen is the floor; five hundred is a luxury. Grow the set
by turning every production failure into a new case.

## 3. Graders: pick the cheapest honest one

A **grader** is a function `(output, expected) -> pass/fail` (or a score). Code graders are free, instant
and repeatable. Use a model only for what code cannot decide.

```mermaid
flowchart TD
    Q["What does 'correct' mean here?"] --> A{"Fixed set of answers?<br/>labels, IDs, yes/no"}
    A -->|"yes"| E["exact_match<br/>or regex"]
    A -->|"no"| B{"A number or date<br/>with a tolerance?"}
    B -->|"yes"| N["numeric_match"]
    B -->|"no"| C{"Structured output?"}
    C -->|"yes"| S["json_has_fields<br/>(schema check)"]
    C -->|"no"| D{"Can you execute it?<br/>code, SQL, a tool call"}
    D -->|"yes"| X["Run it against a test"]
    D -->|"no"| J["LLM judge with a rubric"]
    J --> P["Comparing two systems?<br/>pairwise judge, positions swapped"]
```

Exercises 1–2 build the code graders. Lesson 2 and the exercise docstrings show their traps on purpose:

- `contains("This is not billing", "billing")` is **true** — substring checks cannot read negation.
- `numeric_match("In 2024 the total was 1250", 1250)` fails: the first number is 2024. Ask the model for JSON so the number has a name.
- `{"count": true}` is an `int` in Python (`bool` subclasses `int`): a schema check must special-case it.
- An empty expected string is contained in everything, so `contains` refuses it with a `ValueError`.

> [!IMPORTANT]
> **"No answer" is not "wrong answer", and it is not "negative answer".** An API outage, a reply cut off at
> `max_tokens`, or a judge that returned prose instead of JSON are *failures of the harness*. Record them
> separately (`run_eval` does: `error`, `n_errors`, `error_rate`) or an outage looks like a prompt regression.

## 4. LLM-as-judge

Some qualities (tone, helpfulness, faithfulness to a source) have no code check. A judge is a model call
with a **rubric**. Good judge prompts (see `JUDGE_SYSTEM` in `solutions.py`):

- grade **one criterion** per call, on a **short scale** (1–5 or pass/fail), and say what "5" means
- give the reference answer when you have one; say what the answer is graded *against*
- ask for **reasoning, then the score, as JSON** (exercise 6 parses it defensively)
- say it out loud: *"do not reward length, politeness or a confident tone"*

A judge is a **measuring instrument**, so calibrate it before you trust it: have humans label a sample, run the judge
on the same answers, and compare.

![Calibrating an LLM judge against humans](assets/m11-judge-vs-human.svg)

1. People label a sample once, carefully.
2. The judge grades the *same* answers from a written rubric.
3. Line the two columns up.
4. Count agreements and **read every disagreement**.
5. Here: 83% agreement, κ = 0.67 — and both misses are the two *longest* answers. That is **verbosity bias**.
6. Too low → make the rubric specific ("ignore length"), then…
7. …re-judge the same sample and compare again.
8. High enough (a common bar is ~85% on 50+ examples) → use it at scale, and re-check now and then.

**Cohen's kappa** corrects raw agreement for chance (two raters who both say "pass" 80% of the time agree
a lot by luck). Lesson 4 computes both.

Known judge biases, and the cheap defence for each:

| Bias | Symptom | Defence |
|---|---|---|
| **Position** | prefers whichever answer is shown first | ask twice with positions swapped; flips count as ties |
| **Verbosity** | longer = better | rubric says "ignore length"; check agreement on long vs short |
| **Self-preference** | a model likes its own style | judge with a different model, or a different prompt |
| **Leniency** | gives 4s to everything | calibrate against humans; use pass/fail with a hard rubric |

Pairwise judging ("which is better?") is usually easier and more stable than absolute scores. Exercise 7's
position swap, drawn out:

```mermaid
sequenceDiagram
    participant E as Your eval
    participant J as Judge
    E->>J: Round 1: A = answer_a, B = answer_b
    J-->>E: winner "A" (that is answer_a)
    E->>J: Round 2: A = answer_b, B = answer_a
    J-->>E: winner "B" (that is answer_a again)
    Note over E: Same answer won in both orders, so the verdict is real
    Note over E: If the judge had said "A" both times, it is position-biased: record a tie
```

> [!WARNING]
> Current models have **no `temperature` knob**, so you cannot pin a judge to be deterministic. Expect small
> run-to-run differences, keep judge prompts strict, and measure the judge's agreement *with itself* on a sample.

## 5. Metrics that tell you what to fix

**Accuracy** (passes ÷ cases) is the headline, but it hides which tickets fail. For classification, read the
**confusion matrix**: rows are what the ticket *really* was, columns are what the system *said*. One class,
explained:

![A confusion matrix, explained with one class](assets/m11-confusion-matrix.svg)

1. **TP** — a real billing ticket, labelled billing. The goal.
2. **FN** — a real billing ticket labelled something else: a refund request nobody sees.
3. **FP** — labelled billing but it was not: the billing team wastes time.
4. **TN** — not billing and not labelled billing; usually the largest cell.
5. **Recall** = TP ÷ (TP + FN): of the real billing tickets, how many did we find?
6. **Precision** = TP ÷ (TP + FP): when we say billing, how often are we right?

**F1** is their harmonic mean (it is low if either is low). Which of precision and recall matters is a *business*
question: missing a fraud case (recall) costs more than reviewing a false alarm (precision), and a spam filter is
the reverse. Ask the customer, then put that metric in the gate.

Then **slice**: `accuracy_by_slice` (exercise 4) reports per tag. "93% overall, 0% on non-English tickets" is a
launch blocker that the average buries. Always report the **majority-class baseline** beside a score.

## 6. Statistical honesty

26 cases are not a lot. Every pass rate is an *estimate* with an interval; the **Wilson score interval**
(exercise 5) is the honest one for small samples and for rates near 0% or 100% (the naive ± formula can leave
the 0–1 range).

| Cases (n) | 95% margin around 80% |
|---|---|
| 25 | ± 15 points |
| 100 | ± 8 points |
| 400 | ± 4 points |
| 1,600 | ± 2 points |

Halving the margin costs **four times** the cases. "We gained 3 points" on 25 cases is **one ticket**.

Three habits that keep you honest:

1. **Show the interval.** Two systems whose intervals overlap heavily have not been separated.
2. **Compare on the same cases, in pairs.** Count the tickets that *flipped*: if v2 fixed 5 and broke 2, is that
   different from a fair coin? (Lesson 5's exact sign test says p = 0.45: no evidence.) Fixing 8 and breaking 0 is p < 0.01.
3. **Measure the noise.** Run the *same* prompt several times. If scores wander by 8 points, a 4-point gain
   is noise. Repeat runs, or add cases, before deciding.

## 7. The regression gate in CI

A gate turns "we should check that" into "the build fails if". Store the metrics you accept as a
**baseline** in git. On every prompt change, CI re-runs the eval and compares:

![The CI regression gate](assets/m11-regression-gate.svg)

1. A developer changes a prompt and opens a pull request.
2. The pull request triggers CI, exactly as for a code change.
3. CI runs the eval on the golden dev set.
4. The metrics arrive: accuracy, per-class recall, cost, p95 latency, error rate.
5. The gate loads the baseline committed next to the code.
6. Every metric within tolerance → green check, the PR can merge.
7. A metric regressed → the check fails and the message **names the metric**.

```python
# eval/check.py  (the whole gate is ~10 lines because exercises 4 and 8 did the work)
baseline = json.loads(Path("eval/baseline.json").read_text())
report = run_eval(load_cases(split="dev"), system)
result = regression_gate(baseline, report.metrics(), tolerance=TOLERANCE)
print("\n".join(result.failures) or "eval gate: PASS")
raise SystemExit(0 if result.passed else 1)
```

Design choices that decide whether people trust the gate or learn to ignore it:

- **Tolerance per metric**, set from your *measured noise* (section 6), not a round number. Too tight → flaky,
  and the team starts re-running until green. `regression_gate` takes a number or a per-metric mapping.
- **Gate on the metrics that cost money when they break** — per-class recall, error rate — not only accuracy.
  In lesson 5, prompt v2 *raises* accuracy and the gate still fails it: refund requests were now routed to `bug`.
- **Floating point is a flaky-test factory.** `0.90 - 0.88 > 0.02` is true in IEEE arithmetic; exercise 8 adds
  1e-9 of slack on purpose.
- **Updating the baseline is a deliberate act**, committed in the same PR so reviewers see the delta.
- **Tier the cost.** A 30-case smoke eval on a cheap model per PR; the full set nightly. For big nightly runs the
  Message Batches API processes requests asynchronously at a discount (check current pricing before quoting it).

## 8. Cost and latency are metrics too

A prompt that adds four paragraphs of rules costs more and answers slower on *every* call. An eval that only
reports accuracy will approve it. Lesson 5 tracks both with the given `UsageMeter` (sums `response.usage`) and
`run_eval`'s per-case timer:

| prompt | accuracy | cost per 1,000 tickets | p95 latency |
|---|---|---|---|
| v1 | 65% | $0.0057 | 0.39 s |
| v2 | 77% | $0.0110 | 0.50 s |
| v3 | 96% | $0.0186 | 0.65 s |

(Offline numbers from the simulated model, priced at the $0.10 / $0.50 per million tokens that lesson 5 assumes.
Latency here is simulated: the harness takes a
`timer` argument precisely so tests and lessons never call `time.sleep`.) Put `cost_per_1k_usd` and
`latency_p95_s` in the gate with a budget the product can afford.

## 9. Things that changed / common traps

> [!WARNING]
> Eval tutorials written for older models carry habits that break on current ones.

| Old habit | Now |
|---|---|
| `temperature=0` "so the eval is repeatable" | The parameter is gone (a 400). Runs vary: measure the noise and use intervals. |
| Prefill `{"` to force JSON from a judge | Prefill returns 400. Ask for JSON in the system prompt, parse defensively, or use structured outputs (module 08). |
| `reply.content[0].text` in the judge | Blocks are a list (thinking, text…): join the text blocks (`text_of`). |
| Treat any exception as "the model failed" | An outage or a `max_tokens` cut-off is a harness fact, not a wrong answer. Catch `anthropic.APIError`, nothing broader. |
| Ignore `stop_reason == "refusal"` | A refusal is a graded outcome. Count it as its own metric, not as capability. |
| Judge with the same model, same prompt, as the system | Self-preference. Use a different model or prompt, and calibrate against humans. |
| Tune the prompt on every case you have | Hold some out. Your dev score is optimistic by construction (lesson 5: dev 96%, holdout 75%). |

---

## 🧪 Run the lessons

Each lesson runs **offline** (a *simulated* classifier in [`sim_model.py`](sim_model.py) and hand-written judge
replies, so every number is reproducible) or **live** (the same code with a real model).

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python modules/11_evals/lesson_01_golden_dataset.py` | class balance, the dumb baseline, slices, the split, and a leaked duplicate caught automatically |
| 2 | `uv run python modules/11_evals/lesson_02_graders.py` | exact, contains, numeric and schema graders side by side, with their traps |
| 3 | `uv run python modules/11_evals/lesson_03_run_eval_and_metrics.py` | an eval run: failures, confusion matrix, precision/recall, slices, and an outage kept out of the score |
| 4 | `uv run python modules/11_evals/lesson_04_llm_judge.py` | a judge compared with human labels (agreement, kappa), verbosity bias, and pairwise position-swapping |
| 5 | `uv run python modules/11_evals/lesson_05_statistics_and_gate.py` | confidence intervals, a paired sign test, cost and latency, a gate that fails a "better" prompt, and the holdout reality check |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Each function is a stub that raises `NotImplementedError`.
Implement them top to bottom, running the tests as you go:

```bash
uv run academy test 11       # stops at the first failure, with a readable message
```

| # | Function | Teaches |
|---|---|---|
| 1 | `exact_match`, `contains` | the cheapest graders, and why an empty expectation is a bug |
| 2 | `numeric_match`, `json_has_fields` | tolerance instead of `==`; schema checks; `True` is an `int` |
| 3 | `precision_recall_f1`, `confusion_matrix` | per-class metrics, zero-division, and answers that are not a label |
| 4 | `run_eval`, `accuracy_by_slice` | the loop; timing with an injected clock; API errors are not wrong answers |
| 5 | `wilson_interval` | small-sample honesty |
| 6 | `llm_judge` | judge prompts, defensive JSON parsing, "unusable" ≠ "failed" |
| 7 | `pairwise_judge` | cancelling position bias by asking twice |
| 8 | `regression_gate` | tolerances, lower-is-better metrics, missing metrics, floating-point slack |

> [!TIP]
> The judges take `client` as the first argument, like every function that talks to a model in this course.
> The tests hand in a `FakeAnthropic`, which is also how you would test a real customer's eval harness.
> Then compare with [`solutions.py`](solutions.py). `make solutions` proves the reference passes.

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> Prompt v2 scores 77% on 26 dev cases, v1 scored 65%. Do you ship v2?</summary>

Not on that evidence. 26 cases give about ±15 points, and the intervals overlap. Compare per ticket: v2 fixed 5
and broke 2, which is p ≈ 0.45 under a sign test: indistinguishable from chance. Add cases or repeat runs, and
check *which* tickets broke before deciding.
</details>

<details>
<summary><b>2.</b> A candidate prompt raises accuracy by 12 points but the gate fails on <code>recall_billing</code>. Merge it?</summary>

No: revert it or fix the rule. Accuracy is an average; the customer's cost is concentrated in one class (refund
requests that now go to "bug"). That is exactly why gates watch per-class metrics, not just the headline.
</details>

<details>
<summary><b>3.</b> Why can a <code>contains</code> grader mislead, and what is the safe alternative for a label task?</summary>

`contains("This is not billing", "billing")` passes: substring checks ignore negation and extra labels. For a
fixed label set use `exact_match` after normalising cosmetics (case, punctuation), and make the model answer
with the label only.
</details>

<details>
<summary><b>4.</b> Your judge gives 4s to the two longest answers, and humans failed both. What is it, and how do you fix it?</summary>

Verbosity bias. Make the rubric specific and say "ignore length", re-run on the same human-labelled sample,
and compare agreement (and kappa) again. Do not trust the judge until agreement is high enough on enough examples.
</details>

<details>
<summary><b>5.</b> Three of your 26 API calls returned 529 (overloaded) during an eval. How should they count?</summary>

As **errors**, outside the accuracy: the API failed, not the prompt. Report `n_errors` and `error_rate`, and put
error rate in the gate so a flaky run is visible, then re-run. Counting them as wrong answers blames your prompt
for the provider's bad day.
</details>

<details>
<summary><b>6.</b> Why does <code>pairwise_judge</code> ask twice, and what does a flip mean?</summary>

Judges tend to favour the answer shown first. Swapping the positions and translating the second verdict back
cancels that: the same answer winning both times is a real signal. If the verdict flips, the order decided it,
so the result is a tie with `consistent=False`.
</details>

## 🧭 FDE field notes

- **Build the eval before you build the clever thing.** On day two of an engagement, get 20 real inputs and the
  customer's idea of the right answer. A crude eval now beats a perfect one in week six, and it turns every later
  argument ("is it better?") into a number.
- **The customer's domain expert is your labeller.** Where two experts disagree, you have found a requirement
  nobody wrote down. Put the label guide in the repo next to the dataset.
- **Save every output, not just the score.** One JSONL row per case (input, output, grade, latency, tokens,
  model id, prompt version). "Read the 10 worst failures" is the highest-leverage habit in this job.
- **Version the whole bundle.** A score only compares with another score from the same dataset, grader and
  judge. Change the grader and the prompt in one commit and you can never say which moved the number.
- **Report like a scientist.** Tell the customer "it catches about 9 of 10 billing tickets (±8 points on 100
  cases), weakest on non-English" — not "92% accurate". They will trust the first, and it sets honest expectations.
- **Refresh the set from production.** Every wrong answer a user reports becomes a case. Review the leaked
  and ambiguous ones monthly. An eval that never changes slowly stops measuring the product.
- **RAG has two evals.** For module 10's system: *was the right chunk retrieved?* (a number you can compute with
  no model at all) and *given it, was the answer faithful and cited?* (a judge). Separate them or you will fix the wrong half.

## ➡ Next

[Module 12 · Production LLM engineering](../12_production_llm/README.md) — cost, caching, reliability, observability,
safety and prompt injection: everything that happens after the eval says "ship it".
