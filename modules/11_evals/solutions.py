"""Module 11 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare.

An eval is a loop: ``cases -> run the system -> grade each output -> aggregate -> compare to a
baseline``. Exercises 1-3 are the graders and metrics, 4 the loop, 5 the statistics, 6-7 the
LLM-as-judge, 8 the gate that goes in CI. Only the judges call a model, and they take ``client``
as the first argument so the tests can hand in a FakeAnthropic.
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

import anthropic

from academy.config import MODEL
from academy.llm import text_of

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


# --- Given: data classes and small helpers ---------------------------------------------------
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
    """Equal after ``normalise`` on both sides: "Billing." matches "billing"."""
    return normalise(output) == normalise(expected)


def contains(output: str, expected: str) -> bool:
    """Is ``expected`` somewhere inside ``output`` (ignoring case and extra whitespace)?"""
    needle = " ".join(expected.split()).casefold()
    if not needle:
        # '' is a substring of every string: an empty expectation would pass EVERY output.
        raise ValueError("expected must not be empty: '' is contained in everything")
    return needle in " ".join(output.split()).casefold()


# --------------------------------------------------------------------------- exercise 2 ----
_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")


def numeric_match(
    output: str, expected: float, *, rel_tol: float = 0.01, abs_tol: float = 0.0
) -> bool:
    """Take the FIRST number in ``output`` and compare it to ``expected`` with a tolerance."""
    found = _NUMBER.search(output)
    if found is None:
        return False
    value = float(found.group(0).replace(",", ""))
    return math.isclose(value, expected, rel_tol=rel_tol, abs_tol=abs_tol)


def json_has_fields(output: str, required: dict[str, type]) -> bool:
    """Is ``output`` a JSON object with every required key, each of the right type?"""
    text = output.strip()
    fenced = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.S)
    if fenced:
        text = fenced.group(1)
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return False
    if not isinstance(data, dict):
        return False
    for key, wanted in required.items():
        if key not in data:
            return False
        value = data[key]
        # bool is a subclass of int in Python: {"count": true} must not satisfy "count: int".
        if isinstance(value, bool) and wanted is not bool:
            return False
        if not isinstance(value, wanted):
            return False
    return True


# --------------------------------------------------------------------------- exercise 3 ----
def precision_recall_f1(y_true: Sequence[str], y_pred: Sequence[str], positive: str) -> PRF:
    """Precision, recall and F1 of one class, treating every other label as "negative"."""
    if len(y_true) != len(y_pred):
        raise ValueError(f"length mismatch: {len(y_true)} true labels vs {len(y_pred)} predictions")
    tp = fp = fn = 0
    for truth, pred in zip(y_true, y_pred, strict=True):
        if pred == positive and truth == positive:
            tp += 1
        elif pred == positive:
            fp += 1
        elif truth == positive:
            fn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0  # never predicted it: 0.0, not a crash
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return PRF(precision, recall, f1, support=tp + fn)


def confusion_matrix(
    y_true: Sequence[str], y_pred: Sequence[str], labels: Sequence[str]
) -> dict[str, dict[str, int]]:
    """``matrix[actual][predicted]`` counts, with an extra OTHER column for unknown predictions."""
    if len(y_true) != len(y_pred):
        raise ValueError(f"length mismatch: {len(y_true)} true labels vs {len(y_pred)} predictions")
    matrix = {actual: dict.fromkeys([*labels, OTHER], 0) for actual in labels}
    for truth, pred in zip(y_true, y_pred, strict=True):
        if truth not in matrix:
            raise ValueError(f"gold label {truth!r} is not in labels {list(labels)}")
        matrix[truth][pred if pred in labels else OTHER] += 1
    return matrix


# --------------------------------------------------------------------------- exercise 4 ----
def run_eval(
    cases: Sequence[Case],
    system_fn: Callable[[str], str],
    grader: Callable[[str, str], bool] = exact_match,
    *,
    timer: Callable[[], float] = time.perf_counter,
) -> EvalReport:
    """Run ``system_fn`` on every case, grade it, and time each call."""
    results: list[CaseResult] = []
    for case in cases:
        start = timer()
        try:
            output = system_fn(case.input)
        except anthropic.APIError as exc:
            # The API failed even after the SDK's own retries. That is a fact about the INFRA, not
            # about the answer: record it separately and never count it as a wrong answer. Anything
            # that is not an API error is a bug in the eval itself, so we let it crash.
            results.append(
                CaseResult(case, None, False, f"{type(exc).__name__}: {exc}", timer() - start)
            )
            continue
        latency = timer() - start
        results.append(CaseResult(case, output, grader(output, case.expected), None, latency))
    return EvalReport(results)


def accuracy_by_slice(report: EvalReport) -> dict[str, float]:
    """Accuracy per tag, over scored cases only. A case with 3 tags counts in all 3 slices."""
    outcomes: dict[str, list[bool]] = {}
    for result in report.results:
        if result.error is not None:
            continue
        for tag in result.case.tags:
            outcomes.setdefault(tag, []).append(result.passed)
    return {tag: sum(v) / len(v) for tag, v in sorted(outcomes.items())}


# --------------------------------------------------------------------------- exercise 5 ----
def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% confidence interval for a pass rate. Honest even for small n or rates near 0 or 1."""
    if n < 0 or successes < 0 or successes > n:
        raise ValueError(f"need 0 <= successes <= n, got successes={successes}, n={n}")
    if n == 0:
        return (0.0, 1.0)  # no data: anything is possible
    p = successes / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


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
    """Ask a model to grade ``answer`` against ``rubric``; parse its JSON verdict defensively."""
    parts = [f"<question>{question}</question>", f"<answer>{answer}</answer>"]
    if reference is not None:
        parts.append(f"<reference>{reference}</reference>")
    parts.append(f"<rubric>{rubric}</rubric>")
    reply = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=JUDGE_SYSTEM,
        messages=[{"role": "user", "content": "\n".join(parts)}],
    )
    text = text_of(reply)
    data = extract_json(text)
    if data is None:
        return Verdict(None, None, "", error=f"unparseable judge reply: {text[:80]!r}")
    score = data.get("score")
    if isinstance(score, bool) or not isinstance(score, int) or not 1 <= score <= 5:
        return Verdict(
            None, None, str(data.get("reasoning", "")), error=f"invalid score: {score!r}"
        )
    return Verdict(score, score >= pass_score, str(data.get("reasoning", "")))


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
    """Compare two answers twice, swapping their positions, to cancel the judge's position bias."""

    def ask(first: str, second: str) -> tuple[str, str]:
        content = (
            f"<question>{question}</question>\n<answer_a>{first}</answer_a>\n"
            f"<answer_b>{second}</answer_b>\n<rubric>{rubric}</rubric>"
        )
        reply = client.messages.create(
            model=model,
            max_tokens=max_tokens,
            system=PAIR_SYSTEM,
            messages=[{"role": "user", "content": content}],
        )
        data = extract_json(text_of(reply)) or {}
        winner = data.get("winner")
        return (winner if winner in ("A", "B", "tie") else "unusable"), str(
            data.get("reasoning", "")
        )

    first_winner, first_reason = ask(answer_a, answer_b)
    second_raw, second_reason = ask(answer_b, answer_a)
    # In the second round the positions are swapped, so translate the verdict back.
    second_winner = {"A": "B", "B": "A"}.get(second_raw, second_raw)
    reasons = (first_reason, second_reason)
    if first_winner == second_winner and first_winner != "unusable":
        return PairVerdict(first_winner, True, reasons)
    return PairVerdict("tie", False, reasons)  # disagreement = the order mattered = no real signal


# --------------------------------------------------------------------------- exercise 8 ----
def regression_gate(
    baseline: Mapping[str, float],
    current: Mapping[str, float],
    tolerance: float | Mapping[str, float] = 0.02,
) -> GateResult:
    """Fail when any baseline metric got worse by more than its tolerance."""
    failures: list[str] = []
    deltas: dict[str, float] = {}
    for metric, base in baseline.items():
        tol = tolerance.get(metric, 0.0) if isinstance(tolerance, Mapping) else tolerance
        if tol < 0:
            raise ValueError(f"tolerance for {metric!r} must be >= 0, got {tol}")
        if metric not in current:
            failures.append(f"{metric}: missing from the current run")
            continue
        now = current[metric]
        deltas[metric] = now - base
        lower_better = metric in LOWER_IS_BETTER
        # 1e-9 of slack: 0.90 - 0.88 is 0.020000000000000018 in floating point, and a gate that
        # fails on that would be flaky for no reason.
        worse = now > base + tol + 1e-9 if lower_better else now < base - tol - 1e-9
        if worse:
            failures.append(
                f"{metric}: {base:.3f} -> {now:.3f} "
                f"({'rose' if lower_better else 'fell'} by {abs(now - base):.3f}, tolerance {tol:.3f})"
            )
    return GateResult(passed=not failures, failures=tuple(failures), deltas=deltas)
