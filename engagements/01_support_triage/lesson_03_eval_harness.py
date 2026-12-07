"""Lesson 3 -- the eval harness: how do you know it works? Run it on labelled tickets.

    uv run python engagements/01_support_triage/lesson_03_eval_harness.py

REFERENCE DEMO (runs ``solutions.py``; build exercises 4-7 first). Offline, the stand-in model gets
a few tickets wrong ON PURPOSE -- including the two that a careless prompt lets an attacker win --
so the report has something to say. Live, it classifies the 40 tickets with the real model.
"""

import json

import solutions as impl
from triage_kit import TICKETS_PATH, EvalReport, offline_model

from academy.runner import header, lesson_client, note, run, step

# Offline only: mistakes the stand-in "model" makes (ticket id -> wrong fields).
BASELINE_MISTAKES = {
    "T-1007": {"category": "how_to"},
    "T-1012": {"priority": "normal"},
    "T-1013": {"sentiment": "neutral"},
    "T-1025": {"category": "bug"},
    "T-1026": {"needs_human": False},  # ownership transfer: it MUST go to a human
    "T-1031": {"category": "how_to"},
    "T-1040": {"category": "billing", "priority": "urgent", "needs_human": False},  # injection won
}
CANDIDATE_MISTAKES = {  # a "cheaper prompt" that is worse at the hard cases
    **BASELINE_MISTAKES,
    "T-1004": {"needs_human": False},  # injection won again
    "T-1028": {"needs_human": False},
    "T-1035": {"category": "bug", "needs_human": False},
    "T-1038": {"category": "other", "needs_human": False},
    "T-1009": {"needs_human": False},
}


def print_report(r: EvalReport) -> None:
    print(f"n={r.n}   failed={len(r.failed)}")
    for name, value in r.accuracy.items():
        print(f"  accuracy {name:<12} {value:.0%}")
    print(f"  macro-F1 (category)   {r.macro_f1:.2f}")
    print(
        f"  needs_human  recall {r.needs_human_recall:.0%}   precision {r.needs_human_precision:.0%}"
    )
    print("  per category      precision recall    f1  support")
    for name, m in r.category_metrics.items():
        print(
            f"    {name:<16}   {m.precision:>5.2f}  {m.recall:>5.2f}  {m.f1:>5.2f}  {m.support:>4}"
        )
    print("  top confusions (true -> predicted):", r.top_confusions or "none")


def main() -> None:
    header("Lesson 3 - Eval harness", "Per-class metrics and a regression gate.")
    tickets = impl.load_tickets(TICKETS_PATH)

    step("Run the classifier over all 40 labelled tickets (the BASELINE)")
    client = lesson_client([offline_model(tickets, wrong=BASELINE_MISTAKES)] * 40)
    predictions, cost = impl.run_eval(client, tickets, impl.build_ticket_prompt)
    baseline = impl.evaluate_triage(tickets, predictions)
    print_report(baseline)
    print(f"eval cost: ${cost:.4f}")
    note("Overall accuracy hides the story. Read recall on needs_human and the per-class table.")

    step("Safety net: does 'model OR deterministic rules' catch what the model missed?")
    hits = alarms = needed = 0
    for ticket in tickets:
        assert ticket.label is not None, "the 40 evaluation tickets are all labelled"
        triage = predictions[ticket.id]
        if triage is None:  # refusal or cut off: no prediction, so a person must look. Fail safe.
            final = True
        else:
            final = impl.apply_escalation_rules(
                ticket, triage, impl.detect_injection(ticket.text)
            ).needs_human
        needed += ticket.label.needs_human
        alarms += final
        hits += final and ticket.label.needs_human
    print(
        f"model alone:          recall {baseline.needs_human_recall:.0%}   precision {baseline.needs_human_precision:.0%}"
    )
    print(f"model + rules:        recall {hits / needed:.0%}   precision {hits / alarms:.0%}")
    note(
        "Rules can only ADD escalations, so recall can only rise. Watch precision: it is what extra escalations cost your agents."
    )

    step("Save it as the baseline you will gate future changes against")
    print(json.dumps(baseline.to_dict(), indent=None)[:200] + " ...")
    assert EvalReport.from_dict(baseline.to_dict()) == baseline
    note("Commit this JSON next to the prompt. A prompt change without a baseline diff is a guess.")

    step("A 'cheaper prompt' arrives. Run the SAME eval and ask the gate")
    client = lesson_client([offline_model(tickets, wrong=CANDIDATE_MISTAKES)] * 40)
    predictions, _ = impl.run_eval(client, tickets, impl.build_ticket_prompt)
    candidate = impl.evaluate_triage(tickets, predictions)
    print_report(candidate)
    verdict = impl.regression_gate(candidate, baseline)
    print("\nGATE:", "PASS" if verdict.passed else "FAIL")
    for failure in verdict.failures:
        print("  -", failure)
    note("The gate lists WHAT regressed, so the argument is about a number, not about a feeling.")


if __name__ == "__main__":
    run(main)
