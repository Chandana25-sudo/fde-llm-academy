"""Lesson 3 -- run the eval, then read it: accuracy, confusion matrix, precision/recall, slices.

    uv run python modules/11_evals/lesson_03_run_eval_and_metrics.py

OFFLINE the "model" is a simulated keyword classifier (see sim_model.py) so that every number
below is reproducible. LIVE, the same code classifies the tickets with the real model.
"""

from rich.table import Table

# Lessons use the reference implementation, so they run even before you finish the exercises.
from sim_model import PROMPT_V1, SimClock, make_system, simulated_model
from solutions import (
    OTHER,
    accuracy_by_slice,
    confusion_matrix,
    load_cases,
    precision_recall_f1,
    run_eval,
)

from academy.fakes import FakeAnthropic, api_error
from academy.runner import console, header, is_live, lesson_client, note, run, step

LABELS = ["billing", "bug", "how_to", "account", "other"]


def main() -> None:
    header("Lesson 3 - Running an eval", "cases -> system -> grader -> metrics")
    dev = load_cases(split="dev")
    client = lesson_client([simulated_model] * len(dev))
    clock = None if is_live() else SimClock()
    system = make_system(client, PROMPT_V1, clock=clock)

    step(f"1. Run the {len(dev)} dev cases through prompt v1")
    report = run_eval(dev, system, timer=clock) if clock else run_eval(dev, system)
    print(
        f"  accuracy {report.accuracy:.0%}  ({report.n_passed}/{report.n_scored})   errors {report.n_errors}"
    )
    print(f"  p95 latency {report.latency_p95_s:.2f}s")
    note("One number is a start. The next steps ask WHICH tickets fail, and whether that matters.")

    step("2. Look at the failures themselves (read them all: it is only a few)")
    for r in report.results:
        if not r.passed:
            print(
                f"  {r.case.id:<4} expected {r.case.expected:<8} got {r.output:<8} | {r.case.input[:58]}"
            )
    note("Group them: unknown wording, a rule that is missing, a label you would argue about.")

    step("3. Confusion matrix: rows = what it really was, columns = what the system said")
    y_true = [r.case.expected for r in report.results]
    y_pred = [r.output or "" for r in report.results]
    matrix = confusion_matrix(y_true, y_pred, LABELS)
    table = Table("actual \\ predicted", *LABELS, OTHER)
    for actual in LABELS:
        table.add_row(actual, *(str(matrix[actual][col]) for col in [*LABELS, OTHER]))
    console.print(table)
    note(
        "The diagonal is correct. Off-diagonal cells name the confusions: that is where to edit the prompt."
    )
    note(
        f"The {OTHER} column catches replies that are not a label at all, such as 'Billing issue.'"
    )

    step("4. Precision and recall per class (accuracy alone hides which class is hurting)")
    table = Table("class", "precision", "recall", "f1", "support")
    for label in LABELS:
        prf = precision_recall_f1(y_true, y_pred, label)
        table.add_row(
            label, f"{prf.precision:.2f}", f"{prf.recall:.2f}", f"{prf.f1:.2f}", str(prf.support)
        )
    console.print(table)
    note(
        "precision: when it says 'billing', how often is it right?  recall: of real billing tickets, how many found?"
    )
    note(
        "Which matters depends on the cost: a missed refund request (recall) vs a wrongly escalated one (precision)."
    )

    step("5. Slices: where is it weak?")
    for tag, acc in accuracy_by_slice(report).items():
        print(f"  {tag:<13} {acc:.0%}")
    note("Small slices are anecdotes (2-3 cases), but they tell you what to collect more of.")

    step("6. An outage is not a wrong answer: record it separately")
    flaky = FakeAnthropic(
        [api_error(529, "overloaded")] + [simulated_model] * len(dev)
    )  # always fake
    report = run_eval(dev, make_system(flaky, PROMPT_V1))
    print(
        f"  accuracy {report.accuracy:.0%} over {report.n_scored} scored cases; "
        f"{report.n_errors} error ({report.results[0].error})"
    )
    note("Counting the 529 as a wrong answer would blame the prompt for the API's bad day.")
    note("It still matters: error_rate goes in the regression gate (lesson 5).")


if __name__ == "__main__":
    run(main)
