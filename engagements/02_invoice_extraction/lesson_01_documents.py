"""Lesson 1 -- the documents are the problem: messy text, tricky numbers, arithmetic that must add up.

    uv run python engagements/02_invoice_extraction/lesson_01_documents.py

REFERENCE DEMO: this lesson runs the finished functions from ``solutions.py`` (exercises 1, 2 and 4)
so you can see the behaviour you are building. No model is called: this is the plain-Python half of
the pipeline, and it is the half that decides whether you can trust the model's answer.
"""

import solutions as impl
from invoice_kit import load_documents

from academy.runner import header, note, run, step


def main() -> None:
    header("Lesson 1 - The documents", "ten invoices, five layouts, every number a possible trap")
    docs = load_documents()
    by_id = {d.id: d for d in docs}

    step("Three invoices a regex would not survive")
    for doc_id, why in (
        ("inv_05", "two totals: 'Total this invoice' is the answer, 'Balance due' is a trap"),
        ("inv_08", "Czech: 12 000,00 Kč, d. m. yyyy dates, 'Celkem k úhradě' = total due"),
        ("inv_10", "a credit note: every amount is negative, shown in parentheses"),
    ):
        print(f"--- {doc_id}: {why}")
        print(by_id[doc_id].text)
    note(
        "None of this fits one template. That is why we use a model: it reads layouts, not regexes."
    )

    step("Exercise 1: parse_amount -- every way humans write money")
    for text in (
        "1,234.50",
        "1.234,50",
        "12 345,60",
        "CZK 19 329,75",
        "(49.98)",
        "1'234.50",
        "12O.5O",
        "0,500",
        "N/A",
    ):
        try:
            print(f"  {text!r:>18}  ->  {impl.parse_amount(text)}")
        except ValueError as exc:
            print(f"  {text!r:>18}  ->  ValueError: {exc}")
    note("Decimal, never float: 0.1 + 0.2 is 0.30000000000000004 as a float and 0.3 as a Decimal.")

    step("Exercise 2: reconcile -- do the printed numbers add up?")
    for doc in docs:
        result = impl.reconcile(doc.gold)
        verdict = "ok" if result.ok else ", ".join(result.issues)
        print(f"  {doc.id}  lines add up to {result.computed_subtotal!s:>10}   {verdict}")
    print()
    bad = by_id["inv_06"].gold
    print(
        f"inv_06 prints subtotal {bad.subtotal}, but its lines add up to "
        f"{impl.reconcile(bad).computed_subtotal}."
    )
    note(
        "That is the VENDOR's own error. Gold records what is printed, and the pipeline flags it: "
        "a person decides whether to pay."
    )

    step("Exercise 4: even with a PERFECT extraction, some invoices need a person")
    for doc in docs:
        reasons = impl.review_reasons(doc.gold, impl.reconcile(doc.gold))
        print(f"  {doc.id}  {', '.join(reasons) if reasons else '-'}")
    note(
        "inv_08 is flagged only because 19,329.75 CZK passes the 10,000 threshold, which is "
        "currency-blind. A real deployment converts first. Small things like this are your job."
    )


if __name__ == "__main__":
    run(main)
