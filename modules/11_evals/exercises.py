"""Module 11 -- YOUR exercises. Implement each function, then run:

    uv run academy test 11       # stops at the first failure, with a readable message

Work top to bottom: later exercises reuse earlier ones. Stuck? Read the hint under the function,
re-read the matching section of README.md, and only then peek at solutions.py.

The shape of the module: an eval is ``cases -> run the system -> grade each output -> aggregate ->
compare to a baseline``. Exercises 1-3 are graders and metrics, 4 is the loop, 5 the statistics,
6-7 the LLM-as-judge, 8 the gate that goes in CI. Only the judges call a model, and they take
``client`` as the first argument so the tests can hand in a fake.
"""

from __future__ import annotations

import json
import math
import re
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import anthropic  # noqa: F401  (exercise 4: catch anthropic.APIError)

from academy.config import MODEL
from academy.llm import text_of  # noqa: F401  (exercises 6-7: joins the text blocks of a reply)

DATA_DIR = Path(__file__).resolve().parent / "data"

OTHER = "<other>"  # confusion-matrix column for "the system said something that is not a label"
LOWER_IS_BETTER = frozenset({"cost_usd", "cost_per_1k_usd", "latency_p95_s", "error_rate"})

JUDGE_SYSTEM = """\
You are a strict grader. You receive a QUESTION, an ANSWER to grade, optionally a REFERENCE answer,
and a RUBRIC. Judge the ANSWER only against the rubric. Do not reward length, politeness or a
confident tone. Reply with JSON only: {"reasoning": "<one or two sentences>", "score": <integer 1-5>}"""

PAIR_SYSTEM = """\
You compare two answers to the same QUESTION using the RUBRIC. Ignore the order they are shown in
and ignore length. Reply with JSON only:
{"reasoning": "<one or two sentences>", "winner": "A" | "B" | "tie"}"""


# --- Given: data classes and small helpers. No work needed here. -------------------------------
@dataclass(frozen=True)
class Case:
    """One golden-dataset row. ``expected`` is the gold label or answer."""

    id: str
    input: str
    expected: str
    tags: tuple[str, ...] = ()  # slices to report on, e.g. ("typo", "short")
    split: str = "dev"  # "dev" while you iterate; "holdout" is looked at rarely


@dataclass(frozen=True)
class CaseResult:
    case: Case
    output: str | None  # None when the system failed to produce anything
    passed: bool
    error: str | None = None  # set for API failures: NOT a wrong answer, so never scored
    latency_s: float = 0.0


def percentile(values: Sequence[float], p: float) -> float:
    """Nearest-rank percentile (p in 0..100). Empty -> 0.0."""
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return ordered[rank - 1]


@dataclass
class EvalReport:
    results: list[CaseResult]

    @property
    def n_errors(self) -> int:
        return sum(r.error is not None for r in self.results)

    @property
    def n_scored(self) -> int:
        return len(self.results) - self.n_errors

    @property
    def n_passed(self) -> int:
        return sum(r.passed for r in self.results if r.error is None)

    @property
    def accuracy(self) -> float:
        return self.n_passed / self.n_scored if self.n_scored else 0.0

    @property
    def error_rate(self) -> float:
        return self.n_errors / len(self.results) if self.results else 0.0

    @property
    def latency_p95_s(self) -> float:
        return percentile([r.latency_s for r in self.results], 95)

    def metrics(self) -> dict[str, float]:
        """The numbers a regression gate compares."""
        return {
            "accuracy": self.accuracy,
            "error_rate": self.error_rate,
            "latency_p95_s": self.latency_p95_s,
        }


@dataclass(frozen=True)
class PRF:
    precision: float
    recall: float
    f1: float
    support: int  # how many examples truly are the positive class


@dataclass(frozen=True)
class Verdict:
    """An LLM judge's decision. ``score`` is None when the judge's reply was unusable."""

    score: int | None
    passed: bool | None
    reason: str
    error: str | None = None


@dataclass(frozen=True)
class PairVerdict:
    winner: str  # "A", "B" or "tie"
    consistent: bool  # did the judge pick the same ANSWER in both orders?
    reasons: tuple[str, ...] = ()


@dataclass(frozen=True)
class GateResult:
    passed: bool
    failures: tuple[str, ...]  # human-readable, one per regressed or missing metric
    deltas: dict[str, float]  # current - baseline, for every metric present in both


@dataclass
class UsageMeter:
    """Adds up ``message.usage`` over many calls, so an eval can report what it cost."""

    input_tokens: int = 0
    output_tokens: int = 0
    calls: int = 0

    def add(self, message: Any) -> None:
        self.input_tokens += message.usage.input_tokens
        self.output_tokens += message.usage.output_tokens
        self.calls += 1

    def cost_usd(self, input_per_m: float, output_per_m: float) -> float:
        return (self.input_tokens * input_per_m + self.output_tokens * output_per_m) / 1_000_000


def load_cases(path: Path | None = None, split: str | None = None) -> list[Case]:
    """Read ``data/tickets.jsonl`` (or another JSONL file); optionally keep one split."""
    rows = [
        json.loads(line) for line in (path or DATA_DIR / "tickets.jsonl").read_text().splitlines()
    ]
    cases = [Case(**{**row, "tags": tuple(row.get("tags", ()))}) for row in rows]
    return [c for c in cases if split is None or c.split == split]


def normalise(text: str) -> str:
    """Collapse whitespace, ignore case, strip surrounding quotes and end punctuation."""
    return " ".join(text.split()).casefold().strip(" \"'`.!?,;:")


def extract_json(text: str) -> dict[str, Any] | None:
    """Tolerant JSON-object parser for model replies: plain, in a code fence, or inside prose."""
    candidates = [text.strip()]
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if fenced:
        candidates.append(fenced.group(1))
    braces = re.search(r"\{.*\}", text, re.S)
    if braces:
        candidates.append(braces.group(0))
    for candidate in candidates:
        try:
            value = json.loads(candidate)
        except json.JSONDecodeError:
            continue
        if isinstance(value, dict):
            return value
    return None


# --------------------------------------------------------------------------- exercise 1 ----
def exact_match(output: str, expected: str) -> bool:
    """Is the output the expected answer, ignoring cosmetics? Use ``normalise`` on BOTH sides.

        exact_match("Billing.", "billing")   -> True
        exact_match("not billing", "billing") -> False     (still a different answer)

    The cheapest grader there is -- and the right one whenever the answer space is a fixed label
    set. Its weakness: a correct answer in other words ("the invoice") scores as wrong.
    """
    raise NotImplementedError("exercise 1: exact_match")


def contains(output: str, expected: str) -> bool:
    """Is ``expected`` somewhere inside ``output``? Ignore case and extra whitespace.

        contains("We will  REFUND\\nyou soon.", "refund you")  -> True

    An EMPTY expectation is a bug in the dataset: ``"" in anything`` is True, so it would pass every
    output. Raise ``ValueError`` instead of quietly passing everything.

    (Know the weakness: ``contains("This is not billing", "billing")`` is True.)
    """
    raise NotImplementedError("exercise 1: contains")


# --------------------------------------------------------------------------- exercise 2 ----
def numeric_match(
    output: str, expected: float, *, rel_tol: float = 0.01, abs_tol: float = 0.0
) -> bool:
    """Find the FIRST number in ``output`` and compare it to ``expected`` with a tolerance.

    A number looks like ``-?\\d[\\d,]*(?:\\.\\d+)?`` (``"$1,250.50"`` -> ``1250.5``: remove the
    commas before ``float``). No number in the text -> ``False``. Compare with
    ``math.isclose(value, expected, rel_tol=rel_tol, abs_tol=abs_tol)``.

    Known limitation, on purpose: "In 2024 revenue was 1250" has the first number 2024. Real
    graders often ask the model for JSON (``json_has_fields``) so the number has a name.
    """
    raise NotImplementedError("exercise 2: numeric_match")


def json_has_fields(output: str, required: dict[str, type]) -> bool:
    """Is ``output`` a JSON OBJECT that has every key in ``required`` with the right type?

    * Strip an optional Markdown fence first (```` ```json ... ``` ````).
    * Not valid JSON, or JSON that is not an object (a list, a number) -> ``False``.
    * Extra keys are fine. Check types with ``isinstance(value, wanted_type)``.
    * Trap: ``True`` is an ``int`` in Python. ``{"count": true}`` must NOT satisfy ``{"count": int}``.
    * Prose around the JSON ("Sure! {...}") is NOT accepted here -- this grader is strict.
    """
    raise NotImplementedError("exercise 2: json_has_fields")


# --------------------------------------------------------------------------- exercise 3 ----
def precision_recall_f1(y_true: Sequence[str], y_pred: Sequence[str], positive: str) -> PRF:
    """Precision, recall and F1 for ONE class (``positive``); every other label counts as negative.

        TP = predicted positive and it was positive      FP = predicted positive, was not
        FN = was positive, predicted something else

        precision = TP / (TP + FP)     "when it says billing, how often is it right?"
        recall    = TP / (TP + FN)     "of the real billing tickets, how many did it find?"
        f1        = 2 * precision * recall / (precision + recall)
        support   = TP + FN            how many examples truly were the positive class

    Any division by zero gives 0.0 (a class that was never predicted must not crash the report).
    Different lengths -> ``ValueError``.
    """
    raise NotImplementedError("exercise 3: precision_recall_f1")


def confusion_matrix(
    y_true: Sequence[str], y_pred: Sequence[str], labels: Sequence[str]
) -> dict[str, dict[str, int]]:
    """Count (actual, predicted) pairs: ``matrix[actual][predicted]``.

    * One row per label in ``labels``; one column per label PLUS the column ``OTHER``. Every cell
      exists, even when it is 0.
    * A prediction that is not in ``labels`` ("Billing." or "I'm not sure") is a real answer you
      must not lose: count it in the ``OTHER`` column.
    * A GOLD label that is not in ``labels`` is a dataset bug -> ``ValueError``.
    * Different lengths -> ``ValueError``.

    Hint: ``dict.fromkeys([*labels, OTHER], 0)`` builds one row.
    """
    raise NotImplementedError("exercise 3: confusion_matrix")


# --------------------------------------------------------------------------- exercise 4 ----
def run_eval(
    cases: Sequence[Case],
    system_fn: Callable[[str], str],
    grader: Callable[[str, str], bool] = exact_match,
    *,
    timer: Callable[[], float] = time.perf_counter,
) -> EvalReport:
    """Run ``system_fn(case.input)`` on every case, grade it, and time it.

    For each case, in order:
      1. ``start = timer()``
      2. ``output = system_fn(case.input)``
      3. ``passed = grader(output, case.expected)``; latency = ``timer() - start``
      4. append a ``CaseResult(case, output, passed, None, latency)``

    If ``system_fn`` raises ``anthropic.APIError`` (the API failed even after the SDK's own
    retries) do NOT score it as a wrong answer: append
    ``CaseResult(case, None, False, f"{type(exc).__name__}: {exc}", latency)`` and carry on. Any
    other exception is a bug in YOUR code -- let it propagate (module 07: no ``except Exception``).

    ``timer`` is a parameter so tests can use a fake clock: never call ``time.sleep``.
    """
    raise NotImplementedError("exercise 4: run_eval")


def accuracy_by_slice(report: EvalReport) -> dict[str, float]:
    """Accuracy per tag, over scored results only (skip results that have an ``error``).

    A case with two tags counts in both slices; a case with no tags is in no slice. Return the
    slices in alphabetical order. This is how you find "great on average, terrible on typos".
    """
    raise NotImplementedError("exercise 4: accuracy_by_slice")


# --------------------------------------------------------------------------- exercise 5 ----
def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a pass rate: how sure are you about ``successes / n``?

        p      = successes / n
        denom  = 1 + z^2 / n
        centre = (p + z^2 / (2n)) / denom
        half   = z * sqrt(p(1-p)/n + z^2 / (4 n^2)) / denom
        interval = (centre - half, centre + half)       clamped into [0, 1]

    ``n == 0`` -> ``(0.0, 1.0)`` (no data: anything is possible). ``successes`` outside ``0..n``
    (or negative ``n``) -> ``ValueError``. Sanity check: 8 of 10 is about (0.49, 0.94) -- an
    "80% accurate" system tested on 10 cases might really be 50% or 94%.
    """
    raise NotImplementedError("exercise 5: wilson_interval")


# --------------------------------------------------------------------------- exercise 6 ----
def llm_judge(
    client: Any,
    question: str,
    answer: str,
    rubric: str,
    *,
    reference: str | None = None,
    pass_score: int = 4,
    model: str = MODEL,
    max_tokens: int = 512,
) -> Verdict:
    """Ask a model to grade ``answer`` against ``rubric`` and turn its reply into a ``Verdict``.

    Request: ``client.messages.create(model=..., max_tokens=..., system=JUDGE_SYSTEM,
    messages=[{"role": "user", "content": user}])`` where ``user`` is these lines joined by ``"\\n"``
    (the ``<reference>`` line only when ``reference`` is not None):

        <question>{question}</question>
        <answer>{answer}</answer>
        <reference>{reference}</reference>
        <rubric>{rubric}</rubric>

    Reply: ``text_of(reply)`` -> ``extract_json`` (given). Then:
      * no JSON object -> ``Verdict(None, None, "", error="unparseable judge reply: ...")``
      * ``score`` must be an ``int`` from 1 to 5 (a ``bool``, a string "4", 4.5 or 7 are NOT valid)
        -> otherwise ``Verdict(None, None, reasoning, error=f"invalid score: {score!r}")``
      * valid -> ``Verdict(score, score >= pass_score, reasoning)``

    An unusable verdict is an ERROR, not a failed answer: never turn it into ``passed=False``.
    API errors are not yours to catch here: let them propagate.
    """
    raise NotImplementedError("exercise 6: llm_judge")


# --------------------------------------------------------------------------- exercise 7 ----
def pairwise_judge(
    client: Any,
    question: str,
    answer_a: str,
    answer_b: str,
    rubric: str,
    *,
    model: str = MODEL,
    max_tokens: int = 512,
) -> PairVerdict:
    """Which answer is better? Ask TWICE, swapping the positions, to cancel position bias.

    Each call is ``client.messages.create(model=..., max_tokens=..., system=PAIR_SYSTEM,
    messages=[{"role": "user", "content": user}])`` with ``user`` =

        <question>{question}</question>
        <answer_a>{first}</answer_a>
        <answer_b>{second}</answer_b>
        <rubric>{rubric}</rubric>

    (lines joined by ``"\\n"``). Round 1 shows ``(answer_a, answer_b)``; round 2 shows
    ``(answer_b, answer_a)``. The judge replies ``{"reasoning": ..., "winner": "A"|"B"|"tie"}``
    (use ``extract_json``). In round 2, "A" means YOUR answer_b and vice versa: translate it back.

      * both rounds name the same answer (or both say "tie") -> ``PairVerdict(winner, True, reasons)``
      * they disagree, or either reply is unusable -> ``PairVerdict("tie", False, reasons)``:
        a judge whose verdict flips with the order has told you nothing.

    ``reasons`` is the tuple ``(reason_round_1, reason_round_2)`` (use ``""`` if missing).
    """
    raise NotImplementedError("exercise 7: pairwise_judge")


# --------------------------------------------------------------------------- exercise 8 ----
def regression_gate(
    baseline: Mapping[str, float],
    current: Mapping[str, float],
    tolerance: float | Mapping[str, float] = 0.02,
) -> GateResult:
    """The CI check: did this change make anything worse than the stored baseline?

    For every metric in ``baseline``:
      * missing from ``current`` -> a failure ("<metric>: missing from the current run")
      * otherwise ``deltas[metric] = current - baseline``. Higher is better, EXCEPT metrics named in
        ``LOWER_IS_BETTER`` (latency, cost, error rate). It is a regression when it got worse by
        MORE than the tolerance. Getting worse by exactly the tolerance is allowed.
      * add 1e-9 of slack to that comparison: ``0.90 - 0.88`` is ``0.020000000000000018`` in
        floating point, and a gate that fails on that is flaky for no reason.

    ``tolerance`` is one number for every metric, or a mapping per metric (a metric missing from
    the mapping gets 0.0). A negative tolerance -> ``ValueError``. Metrics that are only in
    ``current`` are ignored (no baseline yet).

    Return ``GateResult(passed=no failures, failures=tuple of messages that name the metric,
    deltas=...)``.
    """
    raise NotImplementedError("exercise 8: regression_gate")
