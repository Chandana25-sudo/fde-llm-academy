"""Lesson 3 -- trust, but verify: arithmetic checks, the review queue, and the mistakes nothing catches.

    uv run python engagements/02_invoice_extraction/lesson_03_review_queue.py

REFERENCE DEMO: runs ``process_document`` and ``ReviewQueue`` (exercises 4, 5 and 10) from
``solutions.py``. Offline, the stand-in model makes FOUR planted mistakes so there is something to
catch; live, you see whatever the real model does with the same ten documents.
"""

import solutions as impl
from invoice_kit import load_documents, offline_extractor

from academy.runner import header, lesson_client, note, run, step

PLANTED = {
    "inv_01": {"total": "560.02"},  # two digits swapped: arithmetic will catch it
    "inv_05": {"total": "6013.40"},  # read 'Balance due' instead of 'Total this invoice'
    "inv_02": {"invoice_date": "2026-02-03"},  # 02.03.2026 read as 3 Feb, not 2 March: silent
    "inv_07": {"invoice_number": "MH-3OO77"},  # OCR letter O for zero: silent
}


def main() -> None:
    header("Lesson 3 - Review queue", "extract -> check -> accept or send to a person")
    docs = load_documents()
    gold = {d.id: d.gold for d in docs}
    client = lesson_client([offline_extractor(docs, mistakes=PLANTED)] * len(docs))
    queue = impl.ReviewQueue()

    step("Run all ten documents through the pipeline")
    results = {}
    for doc in docs:
        result = impl.process_document(client, doc.id, doc.text, queue)
        results[doc.id] = result
        reasons = ", ".join(result.reasons) or "-"
        print(f"  {doc.id}  {result.status:<9} {reasons}")
    stats = queue.stats()
    print(
        f"\n  {stats['auto_accepted']:.0f} of {stats['total']:.0f} accepted automatically "
        f"({stats['auto_rate']:.0%}), {stats['pending']:.0f} waiting for a person."
    )

    step("Which of the model's mistakes did we catch?")
    for doc_id, wrong in PLANTED.items():
        field = next(iter(wrong))
        caught = "CAUGHT  " if results[doc_id].status == "review" else "MISSED  "
        print(
            f"  {caught}{doc_id}.{field} = {wrong[field]!r}  (truth: {getattr(gold[doc_id], field)!r})"
        )
    note(
        "Arithmetic catches wrong amounts. It cannot catch a wrong date or a letter O in an "
        "invoice number: both still look like valid data. Those slip through as 'accepted'."
    )

    step("The reviewer works the queue, worst first")
    while (item := queue.next_for_review()) is not None:
        fixed = gold[item.doc_id]  # in real life: the person edits the form
        queue.resolve(item.doc_id, fixed, reviewer="dana")
        print(f"  dana fixed {item.doc_id}: {', '.join(item.reasons)}")
    stats = queue.stats()
    print(f"\n  pending: {stats['pending']:.0f}   reviewed: {stats['reviewed']:.0f}")

    step("What leaves the building")
    final = {d.id: queue.final_invoice(d.id) for d in docs}
    report = impl.evaluate_extraction(gold, final)
    print(f"  documents fully correct after review: {report.doc_exact_rate:.0%}")
    for doc_id, field in report.mismatches:
        print(f"  still wrong: {doc_id}.{field}")
    note(
        "Accepted does not mean correct. The only way to know how many wrong invoices slip through "
        "is the gold-set evaluation in lesson 4, and a sample audit of accepted invoices in production."
    )


if __name__ == "__main__":
    run(main)
