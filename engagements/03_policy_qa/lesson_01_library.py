"""Lesson 1 -- know the library: six policies, fifty chunks, and the questions we will be judged on.

    uv run python engagements/03_policy_qa/lesson_01_library.py

REFERENCE DEMO: runs ``chunk_policy`` (exercise 1) from ``solutions.py``. No model is called: before
you ask Claude anything, look at what you are going to give it.
"""

import solutions as impl
from policy_kit import load_cases, load_policies, tokenize

from academy.runner import header, note, run, step


def main() -> None:
    header("Lesson 1 - The policy library", "what we search, and what we are asked")
    policies = load_policies()

    step("Six fictional policies from Tidewater Engineering")
    for p in policies:
        sections = sum(line.startswith("## ") for line in p.body.splitlines())
        words = len(p.body.split())
        print(
            f"  {p.id}  v{p.version:<4} effective {p.effective}  {sections:>2} sections {words:>4} words  {p.title}"
        )
    note(
        "Versions and effective dates matter: an answer from a superseded policy is a wrong answer."
    )

    step("One policy, as the file stores it")
    print("\n".join(next(p for p in policies if p.id == "TRV").body.splitlines()[:9]))
    print("  ...")

    step("Exercise 1: chunk_policy -- one chunk per section, long sections split")
    chunks = [c for p in policies for c in impl.chunk_policy(p)]
    print(
        f"  {len(chunks)} chunks in total; {sum('#' in c.id for c in chunks)} came from a split section"
    )
    for c in chunks:
        if c.id in {"TRV-2.3", "WFH-3.1#1", "WFH-3.1#2"}:
            print(f"\n  [{c.id}]  {c.policy_title} > {c.heading}  ({len(c.text.split())} words)")
            print(f"  {c.text[:150]}{'...' if len(c.text) > 150 else ''}")
    note(
        "The chunk id is the citation an employee can look up: 'TRV-2.3' is clause 2.3 of the "
        "travel policy. Splitting keeps one idea per chunk, so the right words stand out."
    )

    step("What the search sees: tokens")
    question = "Can I take a taxi back to the hotel after a late dinner?"
    print(f"  {question!r}")
    print(f"  -> {tokenize(question)}")
    note(
        "Stop words are gone and 'taxis' would match 'taxi'. A keyword search can only find words "
        "that are actually there. Remember this in lesson 2."
    )

    step("The questions we will be judged on")
    cases = load_cases()
    answerable = [c for c in cases if c.answerable]
    print(
        f"  {len(cases)} questions: {len(answerable)} answerable, {len(cases) - len(answerable)} not in the library"
    )
    for c in cases:
        tag = "answerable " if c.answerable else "NOT in docs"
        print(f"  {c.id}  {tag}  [{c.category:<10}] {c.question}")
    note(
        "Half of the questions that are NOT in the library look exactly like policy questions ('Can I "
        "expense my gym membership?'). Making the system say 'I don't know' about those is half the job."
    )


if __name__ == "__main__":
    run(main)
