"""Lesson 4 -- evaluate the whole thing, price it, and decide whether keyword search is enough.

    uv run python engagements/03_policy_qa/lesson_04_eval_and_embeddings.py

REFERENCE DEMO: runs ``ask``, ``evaluate_qa`` and ``diagnose_misses`` (exercises 8 to 10) from
``solutions.py`` over all 31 questions. Offline, the stand-in model makes the same four planted
mistakes as lesson 3; live, you are measuring the real model (about 15 cents).
"""

import solutions as impl
from policy_kit import (
    ANSWER_SYSTEM,
    PRICES,
    build_index,
    load_cases,
    load_policies,
    offline_answerer,
)

from academy import config
from academy.runner import header, lesson_client, note, run, step

FAULTS = {
    "Q02": "invented_citation",
    "Q04": "bad_quote",
    "Q07": "no_citation",
    "Q25": "answers_anyway",
}


def pct(x: float) -> str:
    return f"{x:.0%}"


def main() -> None:
    header("Lesson 4 - Evaluate", "faithful, cited, and honest about what it does not know")
    chunks = [c for p in load_policies() for c in impl.chunk_policy(p)]
    index = build_index(chunks)
    cases = load_cases()
    by_id = {c.id: c for c in cases}
    n = len(cases)
    faults: dict[str, str] = {}  # switched between the two runs below

    def stand_in(kwargs):
        return offline_answerer(cases, faults=faults)(kwargs)

    client = lesson_client([stand_in] * (2 * n))

    step("Exercise 9: the report card, for a careful model and for one with four bad habits")
    reports = {}
    for label, planted in (("careful", {}), ("four planted faults", FAULTS)):
        faults.clear()
        faults.update(planted)
        results = {c.id: impl.ask(client, index, c.question) for c in cases}
        reports[label] = (results, impl.evaluate_qa(cases, results))
    print(f"  {'':<28}{'careful':>9}{'with faults':>13}")
    rows = [
        ("answer accuracy", "answer_accuracy"),
        ("over-refusal rate", "over_refusal_rate"),
        ("citation hit rate", "citation_hit_rate"),
        ("citation precision", "citation_precision"),
        ("refusal accuracy", "refusal_accuracy"),
        ("FALSE ANSWER RATE", "false_answer_rate"),
        ("rejected (unverifiable) rate", "rejected_rate"),
    ]
    for name, attr in rows:
        a, b = (getattr(r, attr) for _, r in reports.values())
        print(f"  {name:<28}{pct(a):>9}{pct(b):>13}")
    note(
        "The checks turned three bad answers into refusals, which shows up as over-refusal, not as "
        "wrong answers. The false answer (the gym) is the one that slipped through."
    )

    step("Every failure, named")
    for label, (_, report) in reports.items():
        print(f"\n  {label}:")
        for case_id, kind in report.failures:
            print(f"    {case_id}  {kind:<13} {by_id[case_id].question}")

    step("Cost: what a month of questions costs")
    results, _ = reports["careful"]
    sample = impl.build_prompt(
        by_id["Q03"].question, impl.retrieve(index.chunks, index.bm25, by_id["Q03"].question)
    )
    tokens_in = round((len(ANSWER_SYSTEM) + len(sample)) / 4)
    tokens_out = 120
    free = n - sum(r.status != "no_sources" for r in results.values())
    print(
        f"  rough size of one call: {tokens_in} tokens in, {tokens_out} out; {free} of {n} questions made no call"
    )
    monthly = 3_200  # the customer's volume (see the README)
    for model in (config.HAIKU, config.SONNET, config.OPUS):
        price_in, price_out = PRICES[model]
        per_call = (tokens_in * price_in + tokens_out * price_out) / 1_000_000
        print(
            f"  {model:<18} ${per_call:.5f} per call   about ${per_call * monthly * (1 - free / n):>6.2f} a month for {monthly:,} questions"
        )
    note(
        "The model bill is tiny. The cost that matters is one wrong answer about parental leave: "
        "choose the model with the false-answer rate you can defend, not the cheapest one."
    )

    step("Exercise 10: is keyword search enough? Decide from the evidence")
    results, _ = reports["careful"]

    def search(q: str):
        return impl.retrieve(index.chunks, index.bm25, q)

    retrieval = impl.evaluate_retrieval(cases, search)
    diagnosis = impl.diagnose_misses(cases, index.chunks, search)
    print(
        f"  recall@4 {pct(retrieval.recall_at_k)}, MRR {retrieval.mrr:.2f}, misses: {', '.join(retrieval.misses)}"
    )
    print(
        f"  vocabulary gaps: {diagnosis['vocabulary_gap']}   ranking misses: {diagnosis['ranking']}"
    )
    note(
        "One vocabulary gap in 23 answerable questions is not a reason to buy a vector database. "
        "Revisit when vocabulary gaps are more than a few percent of REAL questions, or when users "
        "ask in other languages. See the README for the decision."
    )


if __name__ == "__main__":
    run(main)
