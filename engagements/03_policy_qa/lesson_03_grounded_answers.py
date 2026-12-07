"""Lesson 3 -- grounded answers: quotes, citations checked in code, and the refusals.

    uv run python engagements/03_policy_qa/lesson_03_grounded_answers.py

REFERENCE DEMO: runs ``build_prompt``, ``answer_question`` and ``ask`` (exercises 4 to 8) from
``solutions.py``. Offline, a scripted stand-in model answers from the sources it is shown and
misbehaves on purpose in four places; live, you see what the real model does with the same
questions (a few cents).
"""

import solutions as impl
from policy_kit import build_index, load_cases, load_policies, offline_answerer

from academy.runner import header, lesson_client, note, run, step

FAULTS = {
    "Q02": "invented_citation",
    "Q04": "bad_quote",
    "Q07": "no_citation",
    "Q25": "answers_anyway",
}


def show(result) -> None:
    print(f"  [{result.status.upper()}] {result.text}")
    for c in result.citations:
        print(f"      cites {c.label} = {c.chunk_id}  ({c.heading})")
    if result.problems:
        print(f"      problems: {', '.join(result.problems)}")


def main() -> None:
    header("Lesson 3 - Grounded answers", "answer from the sources, or say you cannot")
    chunks = [c for p in load_policies() for c in impl.chunk_policy(p)]
    index = build_index(chunks)
    cases = load_cases()
    by_id = {c.id: c for c in cases}
    client = lesson_client([offline_answerer(cases, faults=FAULTS)] * 12)

    step("What the model receives for Q03 (exercise 5)")
    hits = impl.retrieve(index.chunks, index.bm25, by_id["Q03"].question, k=2)
    print(impl.build_prompt(by_id["Q03"].question, hits))
    note(
        "Numbered sources, then the question, then our reminder LAST. Everything is escaped, so a "
        "question cannot close a tag and write instructions after it."
    )

    step("A good answer: every claim cited, every citation backed by a quote")
    show(impl.ask(client, index, by_id["Q03"].question))
    note("[S1] is only a label for this one prompt. The employee sees the clause id, 'TRV-2.3'.")

    step("Exercises 4 and 6: the model misbehaves, and the checks catch it")
    for qid, what in (
        ("Q02", "cites a source that does not exist"),
        ("Q04", "'quotes' words that are not in the source"),
        ("Q07", "answers without citing anything"),
    ):
        print(f"\n  {qid} ({what})")
        show(impl.ask(client, index, by_id[qid].question))
    note(
        "None of these were shown to the employee. A rejected answer was paid for but is replaced "
        "by an honest 'I don't know'. The model never gets to grade its own citations."
    )

    step("Refusals: two more honest ways to say 'I don't know'")
    for qid, what in (
        ("Q29", "nothing in the library matches: no model call at all"),
        ("Q26", "the library is about leave, but not about this: the model declines"),
    ):
        print(f"\n  {qid} ({what})")
        show(impl.ask(client, index, by_id[qid].question))
    note(
        "The first costs nothing, so do it first. The second needs the model to say no, and prompts for that."
    )

    step("What verification does NOT prove")
    print(f"\n  Q25 (a near miss: {by_id['Q25'].question})")
    result = impl.ask(client, index, by_id["Q25"].question)
    show(result)
    note(
        "The model quoted a real sentence from a real policy, so every check passed, and the answer "
        "is still wrong: the policy never mentions gyms. Verification catches fabrication, not "
        "irrelevance. Only the evaluation in lesson 4 can see this."
    )


if __name__ == "__main__":
    run(main)
