"""Lesson 2 -- find the evidence: BM25 search, a refusal threshold, and measuring retrieval.

    uv run python engagements/03_policy_qa/lesson_02_retrieval.py

REFERENCE DEMO: runs ``retrieve``, ``evaluate_retrieval`` and ``diagnose_misses`` (exercises 2, 3
and 10) from ``solutions.py``. No model is called: retrieval is plain code, and if it fails the
model never even sees the evidence.
"""

import solutions as impl
from policy_kit import build_index, load_cases, load_policies

from academy.runner import header, note, run, step


def main() -> None:
    header("Lesson 2 - Retrieval", "find the right clause, or find nothing")
    chunks = [c for p in load_policies() for c in impl.chunk_policy(p)]
    index = build_index(chunks)
    cases = load_cases()
    by_id = {c.id: c for c in cases}

    step("Exercise 2: three questions, their hits and their BM25 scores")
    for qid in ("Q03", "Q16", "Q24"):
        question = by_id[qid].question
        hits = impl.retrieve(index.chunks, index.bm25, question, min_score=0.01)
        print(f"\n  {question}")
        if not hits:
            print("    (no chunk contains any of these words)")
        for h in hits:
            print(f"    {h.score:5.1f}  {h.chunk.id:<10} {h.chunk.heading}")
    note(
        "Q03 has a clear winner. Q16 ('dodgy link') barely scores: 'email' is the only distinctive word it "
        "shares. Q24 (pension) only brushes against unrelated clauses, all under the 2.0 threshold, so "
        "retrieval returns nothing and the refusal costs nothing."
    )

    step("The threshold is a trade-off, so measure it")
    print(f"  {'min_score':>9} {'recall@4':>9} {'MRR':>6} {'noisy':>6}  misses")
    for min_score in (0.0, 2.0, 3.0, 5.0, 8.0):

        def search(q: str, ms: float = min_score):
            return impl.retrieve(index.chunks, index.bm25, q, k=4, min_score=ms)

        r = impl.evaluate_retrieval(cases, search, k=4)
        print(
            f"  {min_score:>9} {r.recall_at_k:>9.0%} {r.mrr:>6.2f} {len(r.noisy):>6}  {', '.join(r.misses)}"
        )
    note(
        "Raise the threshold and fewer unanswerable questions reach the model ('noisy' falls), but "
        "real questions start missing. 'noisy' never reaches zero without losing recall: the model "
        "and the verification must handle the rest. We ship 2.0."
    )

    step("Exercise 10: why did the search miss?")

    def default_search(q: str):
        return impl.retrieve(index.chunks, index.bm25, q)

    report = impl.evaluate_retrieval(cases, default_search)
    diagnosis = impl.diagnose_misses(cases, index.chunks, default_search)
    for qid in report.misses:
        kind = "vocabulary_gap" if qid in diagnosis["vocabulary_gap"] else "ranking"
        print(f"  {qid} [{kind}] {by_id[qid].question}")
        print(f"        evidence: {', '.join(by_id[qid].evidence)}")
    note(
        "Q08 ('grandmother passed away, time off') shares no word with the bereavement clause "
        "('death', 'leave'): a true vocabulary gap, where embeddings would help. Q05 ('alcoholic' "
        "vs 'alcohol') shares other words with it, so this is a ranking miss: try stemming first."
    )


if __name__ == "__main__":
    run(main)
