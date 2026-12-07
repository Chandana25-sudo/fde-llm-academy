"""Lesson 5 -- statistical honesty, cost/latency, and the regression gate that goes in CI.

    uv run python modules/11_evals/lesson_05_statistics_and_gate.py

The loop: change the prompt -> run the eval -> compare to the baseline -> keep or revert.
(Offline this runs ~115 tiny simulated calls; live it makes the same number of real, tiny calls.)
"""

import json
import math
import statistics

from rich.table import Table

# Lessons use the reference implementation, so they run even before you finish the exercises.
from sim_model import PROMPTS, SimClock, make_system, simulated_model
from solutions import (
    UsageMeter,
    load_cases,
    precision_recall_f1,
    regression_gate,
    run_eval,
    wilson_interval,
)

from academy.runner import console, header, is_live, lesson_client, note, run, step

HAIKU_IN, HAIKU_OUT = 0.10, 0.50  # $ per million tokens
TOLERANCE = {  # what the product can afford, per metric
    "accuracy": 0.02,
    "recall_billing": 0.02,
    "latency_p95_s": 0.5,
    "cost_per_1k_usd": 0.02,
    "error_rate": 0.0,
}


def sign_test_p(fixed: int, broken: int) -> float:
    """Two-sided exact sign test: if the change did nothing, fixes and breaks are a fair coin."""
    n = fixed + broken
    tail = sum(math.comb(n, k) for k in range(min(fixed, broken) + 1)) / 2**n
    return min(1.0, 2 * tail)


def main() -> None:
    header("Lesson 5 - Statistics, cost and the gate", "How much can you believe a number?")
    client = lesson_client([simulated_model] * 400)
    dev = load_cases(split="dev")
    holdout = [c for c in load_cases(split="holdout") if c.id != "b10"]  # b10 leaked: lesson 1

    results = {}
    for version, prompt in PROMPTS.items():
        meter, clock = UsageMeter(), (None if is_live() else SimClock())
        system = make_system(client, prompt, meter=meter, clock=clock)
        report = run_eval(dev, system, timer=clock) if clock else run_eval(dev, system)
        results[version] = (report, meter)
    held = run_eval(holdout, make_system(client, PROMPTS["v3"]))

    step("1. Small samples: every accuracy comes with an interval")
    for version, (report, _) in results.items():
        low, high = wilson_interval(report.n_passed, report.n_scored)
        print(
            f"  {version} on dev: {report.accuracy:.0%}  95% CI [{low:.0%} - {high:.0%}]  (n={report.n_scored})"
        )
    note(
        "Offline numbers: v1's and v2's intervals overlap almost completely. With 26 cases you cannot tell them apart."
    )
    table = Table("cases (n)", "margin around 80%")
    for n in (25, 100, 400, 1600):
        low, high = wilson_interval(round(0.8 * n), n)
        table.add_row(str(n), f"+/- {(high - low) / 2 * 100:.0f} points")
    console.print(table)
    note("Halving the margin takes 4x the cases. 'We gained 3 points' on 25 cases is one ticket.")

    step(
        "2. Run-to-run noise: the same prompt, five runs (illustrative numbers, not measured here)"
    )
    runs = [0.77, 0.69, 0.81, 0.73, 0.77]
    print(f"  {runs}  mean {statistics.mean(runs):.2f}, spread {max(runs) - min(runs):.2f}")
    note(
        "Real models vary between identical runs, and current models give you no temperature to pin."
    )
    note(
        "A difference smaller than the spread is noise: repeat runs (3-5) or add cases before deciding."
    )

    step("3. Paired comparison: did the SAME tickets flip, and which way?")
    for new in ("v2", "v3"):
        old_pass = [r.passed for r in results["v1"][0].results]
        new_pass = [r.passed for r in results[new][0].results]
        fixed = sum(not o and n for o, n in zip(old_pass, new_pass, strict=True))
        broken = sum(o and not n for o, n in zip(old_pass, new_pass, strict=True))
        print(
            f"  v1 -> {new}: fixed {fixed}, broke {broken}, sign-test p = {sign_test_p(fixed, broken):.2f}"
        )
    note(
        "Offline: v2 fixed 5 and broke 2 (p=0.45: no evidence it beats v1). v3 fixed 8 and broke 0 (p<0.01)."
    )

    step("4. Cost and latency are metrics too (Haiku prices; latency is simulated offline)")
    table = Table("prompt", "accuracy", "input tokens", "cost per 1,000 tickets", "p95 latency")
    metrics = {}
    for version, (report, meter) in results.items():
        cost_1k = meter.cost_usd(HAIKU_IN, HAIKU_OUT) / report.n_scored * 1000
        billing = precision_recall_f1(
            [r.case.expected for r in report.results],
            [r.output or "" for r in report.results],
            "billing",
        )
        metrics[version] = {
            **report.metrics(),
            "recall_billing": billing.recall,
            "cost_per_1k_usd": cost_1k,
        }
        table.add_row(
            version,
            f"{report.accuracy:.0%}",
            str(meter.input_tokens),
            f"${cost_1k:.4f}",
            f"{report.latency_p95_s:.2f}s",
        )
    console.print(table)
    note(
        "Longer prompts cost more and answer slower, on EVERY call. An eval that ignores this approves it."
    )

    step("5. The regression gate: compare each candidate with the stored baseline")
    baseline = {k: round(v, 4) for k, v in metrics["v1"].items()}
    print("  baseline.json (committed to git):", json.dumps(baseline))
    for candidate in ("v2", "v3"):
        verdict = regression_gate(baseline, metrics[candidate], TOLERANCE)
        print(
            f"\n  candidate {candidate}: {'PASS' if verdict.passed else 'FAIL'}   (accuracy {metrics[candidate]['accuracy']:.0%})"
        )
        for failure in verdict.failures:
            print(f"    x {failure}")
    note(
        "Offline: v2 gains accuracy but loses billing recall: refund requests now get routed to 'bug'. The gate"
    )
    note("catches what the headline number hides. Decision: revert v2 (or fix the rule), keep v3.")

    step("6. Last: look at the holdout ONCE, and believe it more than dev")
    low, high = wilson_interval(held.n_passed, held.n_scored)
    print(
        f"  v3 holdout: {held.accuracy:.0%}  95% CI [{low:.0%} - {high:.0%}]  (n={held.n_scored})   vs dev {results['v3'][0].accuracy:.0%}"
    )
    note(
        "We tuned v3 on the dev failures, so dev is optimistic. The holdout is the honest estimate."
    )
    note(
        "Merge v3, then commit its metrics as the new baseline.json IN THE SAME PR, so reviewers see the delta."
    )


if __name__ == "__main__":
    run(main)
