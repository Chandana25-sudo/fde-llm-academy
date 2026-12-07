"""Lesson 2 -- graders: the function that turns an output into pass/fail.

    uv run python modules/11_evals/lesson_02_graders.py

Prefer the cheapest grader that really measures what you care about. Code graders are free,
instant and perfectly repeatable; save the LLM judge (lesson 4) for what code cannot check.
"""

from rich.table import Table

# Lessons use the reference implementation, so they run even before you finish the exercises.
from solutions import contains, exact_match, json_has_fields, numeric_match

from academy.runner import console, header, note, run, step


def tick(value: bool) -> str:
    return "pass" if value else "FAIL"


def main() -> None:
    header("Lesson 2 - Graders", "Exact, contains, numeric, schema: all plain functions.")

    step("1. A label task: the gold answer is 'billing'. How do the graders treat real outputs?")
    table = Table("model output", "exact_match", "contains")
    outputs = [
        "billing",
        "Billing.",
        "It looks like a billing issue.",
        "This is not billing",
        "billing or account?",
        "",
    ]
    for out in outputs:
        table.add_row(repr(out), tick(exact_match(out, "billing")), tick(contains(out, "billing")))
    console.print(table)
    note(
        "exact_match is strict about words but forgives cosmetics. contains forgives wording -- and"
    )
    note(
        "also passes 'This is not billing'. Neither is right everywhere: pick per task, then test the grader."
    )

    step("2. Numbers: compare with a tolerance, not with ==")
    table = Table("model output", "expected", "numeric_match", "why")
    rows = [
        ("The total is $1,250.50.", 1250.5, "commas and a currency sign are handled"),
        ("About 1,262 dollars", 1250, "0.96% off, inside the default 1%"),
        ("About 1,300 dollars", 1250, "4% off: outside"),
        ("In 2024 the total was 1250", 1250, "the FIRST number is 2024: a known limit"),
    ]
    for out, expected, why in rows:
        table.add_row(repr(out), str(expected), tick(numeric_match(out, expected)), why)
    console.print(table)
    note("Fix for the last row: ask the model for JSON {'total': 1250} so the number has a name.")

    step("3. Structure: did we get an object with the fields our code needs?")
    schema = {"label": str, "confidence": float}
    table = Table("model output", "json_has_fields")
    samples = [
        '{"label": "bug", "confidence": 0.93}',
        '```json\n{"label": "bug", "confidence": 0.93}\n```',
        '{"label": "bug"}',
        '{"label": "bug", "confidence": "high"}',
        'Sure! {"label": "bug", "confidence": 0.93}',
    ]
    for sample in samples:
        table.add_row(repr(sample), tick(json_has_fields(sample, schema)))
    console.print(table)
    note(
        "The last row fails on purpose: if production code does json.loads(reply), the chatty reply crashes it."
    )
    note(
        "Module 08's structured outputs make this class of failure rare; the grader proves it stays rare."
    )

    step("4. Which grader? Start at the top and stop at the first that works")
    ladder = [
        "1. exact match / regex  -> fixed label sets, IDs, yes/no",
        "2. numeric tolerance    -> amounts, dates, counts",
        "3. schema / parse check -> 'is it valid JSON with these fields?'",
        "4. run it               -> generated code or SQL: execute it against a test",
        "5. LLM judge            -> tone, helpfulness, faithfulness, 'is this a good summary?'",
    ]
    print("\n".join(f"  {line}" for line in ladder))
    note(
        "A grader is code too. Give it its own tests: feed it known-good and known-bad outputs first."
    )


if __name__ == "__main__":
    run(main)
