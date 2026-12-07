"""Lesson 1 -- the golden dataset: the part of an eval that matters most (and is checked least).

    uv run python modules/11_evals/lesson_01_golden_dataset.py

No model call here. We open the dataset the way an FDE does on day one -- and audit it before
trusting a single score computed from it.
"""

import re
from collections import Counter

from rich.table import Table

# Lessons use the reference implementation, so they run even before you finish the exercises.
from solutions import load_cases

from academy.runner import console, header, note, run, step


def fingerprint(text: str) -> str:
    """Lowercase letters and digits only: catches copies that differ in punctuation or case."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def main() -> None:
    cases = load_cases()
    header(
        "Lesson 1 - The golden dataset",
        f"{len(cases)} Acme support tickets, each with a human-assigned label.",
    )
    dev, holdout = load_cases(split="dev"), load_cases(split="holdout")

    step("1. What one case looks like")
    print(" ", cases[0])
    note(
        "id (to find it again), input, expected (the gold label), tags (slices), split (dev or holdout)."
    )

    step("2. Class balance, and the dumbest possible baseline")
    counts = Counter(c.expected for c in cases)
    table = Table("label", "cases", "share")
    for label, n in counts.most_common():
        table.add_row(label, str(n), f"{n / len(cases):.0%}")
    console.print(table)
    label, n = counts.most_common(1)[0]
    print(
        f"  A system that always answers {label!r} scores {n / len(cases):.0%}. Anything below that is broken."
    )
    note(
        "Report the majority-class baseline next to every score. 'Accuracy 70%' means little without it."
    )

    step("3. Slices: the edge cases you chose on purpose")
    tags = Counter(tag for c in cases for tag in c.tags)
    print("  ", dict(tags.most_common()))
    note(
        "Averages hide failures. Tag typos, other languages, multi-intent tickets, very short ones."
    )

    step("4. The split: iterate on dev, look at holdout rarely")
    print(f"  dev: {len(dev)} cases   holdout: {len(holdout)} cases")
    missing = {c.expected for c in dev} - {c.expected for c in holdout}
    print(f"  labels present in dev but absent from holdout: {sorted(missing) or 'none'}")
    note("Every time you read a dev failure and tweak the prompt, dev gets a little less honest.")
    note(
        "The holdout is your one reality check. Look at it when you are done, not while you iterate."
    )

    step("5. Leakage: the same ticket on both sides of the split")
    seen = {fingerprint(c.input): c for c in dev}
    leaks = [(seen[fingerprint(c.input)], c) for c in holdout if fingerprint(c.input) in seen]
    for in_dev, in_holdout in leaks:
        print(f"  dev {in_dev.id}: {in_dev.input!r}")
        print(f"  holdout {in_holdout.id}: {in_holdout.input!r}")
    note(
        f"{len(leaks)} leaked pair(s). A holdout case that the prompt has already seen proves nothing."
    )
    note(
        "Fix: delete it from the holdout and re-check. Near-duplicates (paraphrases) need an embedding search."
    )

    step("6. Cases a human would argue about")
    for c in cases:
        if "ambiguous" in c.tags:
            print(f"  {c.id}: {c.input!r} -> {c.expected}")
    note("Keep them, tag them, and do not expect 100%. Two labelers should agree on most cases;")
    note(
        "measure that on a sample. If they cannot agree, the model never will, and the label guide is the bug."
    )


if __name__ == "__main__":
    run(main)
