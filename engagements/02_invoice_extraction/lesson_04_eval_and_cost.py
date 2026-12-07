"""Lesson 4 -- measure it, then price it: field-level evaluation and the 100k-a-month estimate.

    uv run python engagements/02_invoice_extraction/lesson_04_eval_and_cost.py

REFERENCE DEMO: runs ``evaluate_extraction`` and ``estimate_cost`` (exercises 6 to 9) from
``solutions.py``. Offline, two scripted stand-in models play "the strong model" and "the cheap
model", each with its own planted mistakes, so the comparison has something to find. Live, you
are comparing two real models on the same ten documents (about two cents).
"""

import json

import solutions as impl
from invoice_kit import EXTRACT_SYSTEM, SCALAR_FIELDS, load_documents, offline_extractor

from academy import config
from academy.runner import header, lesson_client, note, run, step

STRONG = {
    "inv_01": {"total": "560.02"},
    "inv_05": {"total": "6013.40"},
    "inv_07": {"invoice_number": "MH-3OO77"},
}
CHEAP = {
    **STRONG,
    "inv_02": {"invoice_date": "2026-02-03"},
    "inv_08": {"currency": "EUR"},
    "inv_03": {"vendor_name": "Lumen Print & Company"},  # harmless: a fuzzy match is still a match
    "inv_10": {  # read the credit note as an ordinary invoice: the arithmetic still adds up!
        "line_items": [
            {
                "description": "Stapler, heavy duty",
                "quantity": "2",
                "unit_price": "24.99",
                "amount": "49.98",
            }
        ],
        "subtotal": "49.98",
        "tax": "4.12",
        "total": "54.10",
    },
}


def run_model(client, docs, label, model):
    queue = impl.ReviewQueue()
    for doc in docs:
        impl.process_document(client, doc.id, doc.text, queue, model=model)
    pred = {i: item.invoice for i, item in queue.items.items()}
    return label, queue, pred


def main() -> None:
    header(
        "Lesson 4 - Evaluate and price",
        "field-level scores, silent errors, and 100k invoices a month",
    )
    docs = load_documents()
    gold = {d.id: d.gold for d in docs}

    step("Field-level accuracy: strong model vs cheap model")
    n = len(docs)
    client = lesson_client(
        [offline_extractor(docs, mistakes=STRONG)] * n
        + [offline_extractor(docs, mistakes=CHEAP)] * n
    )
    runs = [
        run_model(client, docs, "strong", config.SONNET),
        run_model(client, docs, "cheap", config.HAIKU),
    ]
    print(f"  {'field':<16}" + "".join(f"{label:>9}" for label, _, _ in runs))
    reports = {label: impl.evaluate_extraction(gold, pred) for label, _, pred in runs}
    for name in SCALAR_FIELDS:
        print(
            f"  {name:<16}"
            + "".join(f"{reports[label].field_accuracy[name]:>9.0%}" for label, _, _ in runs)
        )
    print(
        f"  {'whole document':<16}"
        + "".join(f"{reports[label].doc_exact_rate:>9.0%}" for label, _, _ in runs)
    )
    print(
        f"  {'line recall':<16}"
        + "".join(f"{reports[label].line_recall:>9.0%}" for label, _, _ in runs)
    )
    note(
        "One blended number would hide the pattern: the cheap model is fine on text fields and "
        "worse on dates and currency, which no arithmetic check can see."
    )

    step("Silent errors: wrong AND automatically accepted. This is the number that hurts.")
    for label, queue, pred in runs:
        accepted = {i: pred[i] for i, item in queue.items.items() if item.status == "auto_accepted"}
        accepted_gold = {i: gold[i] for i in accepted}
        report = impl.evaluate_extraction(accepted_gold, accepted)
        wrong = [i for i, _ in report.mismatches]
        print(
            f"  {label:<7} accepted {len(accepted)} of {len(docs)};  "
            f"wrong among them: {len(set(wrong))}  {sorted(set(wrong)) or ''}"
        )
    note(
        "The cheap model is cheaper per invoice but lets a credit note through as an invoice. Whether "
        "that is acceptable is a conversation with the customer, not a coding decision."
    )

    step("Exercise 9: what will 100,000 invoices a month cost?")
    avg_in = round(sum(len(EXTRACT_SYSTEM) + len(d.text) for d in docs) / len(docs) / 4)
    avg_out = round(sum(len(json.dumps(d.gold.model_dump())) for d in docs) / len(docs) / 4)
    print(f"  rough token estimate per invoice (chars / 4): {avg_in} in, {avg_out} out")
    print(
        f"  {'model':<18}{'per invoice':>13}{'per month':>13}{'batch':>13}{'batch+3% retries':>19}"
    )
    for model in (config.HAIKU, config.SONNET, config.OPUS):
        plain = impl.estimate_cost(100_000, avg_in, avg_out, model)
        batch = impl.estimate_cost(100_000, avg_in, avg_out, model, batch=True)
        both = impl.estimate_cost(100_000, avg_in, avg_out, model, batch=True, retry_rate=0.03)
        print(
            f"  {model:<18}{'$' + format(plain.per_invoice, '.5f'):>13}"
            f"{'$' + format(plain.monthly, ',.0f'):>13}{'$' + format(batch.monthly, ',.0f'):>13}"
            f"{'$' + format(both.monthly, ',.0f'):>19}"
        )
    note(
        "Tokens are estimated from characters here. In your engagement, average real response.usage."
    )

    step("...and compare it with the cost of the people who review")
    per_review_minutes, hourly = 2.0, 30.0  # illustrative; ask the customer for real numbers
    for label, queue, _ in runs:
        stats = queue.stats()
        review_rate = 1 - stats["auto_rate"]
        labour = 100_000 * review_rate * per_review_minutes / 60 * hourly
        print(
            f"  {label:<7} {review_rate:>4.0%} of invoices reviewed  ->  ${labour:>9,.0f} a month of review time"
        )
    note(
        "This sample is deliberately nasty (half of it is traps), so 50% is not a forecast. Even at a "
        "10% review rate the labour would be about $10,000 a month against a model bill of a few "
        "hundred: the lever is the share a person must touch, not the price per token."
    )


if __name__ == "__main__":
    run(main)
