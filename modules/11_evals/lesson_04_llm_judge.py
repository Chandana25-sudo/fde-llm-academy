"""Lesson 4 -- LLM-as-judge: when no code can grade it, a model grades it. Calibrate before you trust it.

    uv run python modules/11_evals/lesson_04_llm_judge.py

Offline, the judge's replies are hand-written (some of them deliberately wrong, as real judges are).
The workflow is the real one: write a rubric, compare the judge with human labels, fix, re-compare.
"""

import json

from anthropic.types import Message
from rich.table import Table

# Lessons use the reference implementation, so they run even before you finish the exercises.
from solutions import DATA_DIR, JUDGE_SYSTEM, llm_judge, pairwise_judge

from academy.fakes import text_message
from academy.runner import console, header, lesson_client, note, run, step

RUBRIC_V1 = (
    "Pass if the reply is correct under Acme's policy and tells the customer what to do next."
)
RUBRIC_V2 = (
    "Acme policy: full refund within 30 days of purchase, store credit after that. Pass ONLY if the "
    "reply states the right outcome for the stated number of days AND tells the customer the next "
    "step. Ignore length, tone and enthusiasm."
)

FIRST_PASS = [
    5,
    2,
    5,
    2,
    4,
    5,
    4,
    1,
    4,
    5,
    2,
    5,
]  # rubric v1: fooled by the two long, wrong replies
SECOND_PASS = [5, 2, 5, 2, 2, 5, 4, 1, 1, 5, 2, 3]  # rubric v2: fixed those, now too strict on j12


def reply(score: int) -> Message:
    return text_message(json.dumps({"reasoning": "Scripted for the lesson.", "score": score}))


def pair(winner: str) -> Message:
    return text_message(json.dumps({"reasoning": "Scripted for the lesson.", "winner": winner}))


# Replies in the order the lesson asks: 12 + 12 judgements, then 2 + 2 pairwise rounds.
CANNED = [reply(s) for s in FIRST_PASS + SECOND_PASS] + [pair("A"), pair("B"), pair("A"), pair("A")]


def kappa(a: list[bool], b: list[bool]) -> float:
    """Cohen's kappa: agreement beyond what two raters would reach by chance (1 = perfect, 0 = chance)."""
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b, strict=True)) / n
    chance = sum((a.count(v) / n) * (b.count(v) / n) for v in (True, False))
    return (observed - chance) / (1 - chance)


def main() -> None:
    header(
        "Lesson 4 - LLM-as-judge", "Judges are measurement instruments. Calibrate them like one."
    )
    client = lesson_client(CANNED)
    items = [
        json.loads(line) for line in (DATA_DIR / "judge_calibration.jsonl").read_text().splitlines()
    ]
    human = [item["human_pass"] for item in items]

    step("1. What the judge is told: a system prompt, then question + answer + rubric in tags")
    print(JUDGE_SYSTEM, "\n")
    print(
        f"<question>{items[0]['question']}</question>\n<answer>{items[0]['answer'][:50]}...</answer>\n<rubric>...</rubric>"
    )
    note(
        "Design rules: one criterion per judge call, a short scale (1-5 or pass/fail), reasoning first,"
    )
    note("JSON out, and an explicit 'do not reward length'. Say what the answer is graded AGAINST.")

    def judge_all(rubric: str) -> list[bool]:
        verdicts = [llm_judge(client, i["question"], i["answer"], rubric) for i in items]
        assert all(v.passed is not None for v in verdicts), (
            "an unusable verdict must be handled, not guessed"
        )
        return [bool(v.passed) for v in verdicts]

    for number, (name, rubric) in enumerate(
        [("v1 (vague)", RUBRIC_V1), ("v2 (specific)", RUBRIC_V2)]
    ):
        step(f"2. Judge all {len(items)} human-labelled answers with rubric {name}")
        verdicts = judge_all(rubric)
        if number == 0:  # the full table once; the second round only needs its summary
            table = Table("id", "answer (start)", "human", "judge", "")
            for item, mine, theirs in zip(items, human, verdicts, strict=True):
                flag = "" if mine == theirs else "<-- DISAGREE"
                table.add_row(item["id"], item["answer"][:30], str(mine), str(theirs), flag)
            console.print(table)
        agree = sum(m == j for m, j in zip(human, verdicts, strict=True))
        print(
            f"  agreement {agree}/{len(items)} = {agree / len(items):.0%}   Cohen's kappa = {kappa(human, verdicts):.2f}"
        )
        wrong = [
            (i["id"], len(i["answer"]))
            for i, m, j in zip(items, human, verdicts, strict=True)
            if m != j
        ]
        print(f"  disagreements (id, answer length in characters): {wrong}")
    note(
        "v1: the judge passed the two LONGEST answers, both wrong. That is verbosity bias, found by"
    )
    note(
        "comparing with humans. v2 fixes it but is now harsh on a short correct reply: tune again, re-measure."
    )
    note(
        "A common bar: ~85% agreement on 50+ human-labelled examples before you trust a judge at scale."
    )

    step("3. Pairwise judging: 'which is better?' is easier for a model than 'what score?'")
    a, b = items[2]["answer"], items[1]["answer"]
    good = pairwise_judge(client, items[2]["question"], a, b, RUBRIC_V2)
    print(f"  steady judge  -> winner={good.winner}  consistent={good.consistent}")
    biased = pairwise_judge(client, items[2]["question"], a, b, RUBRIC_V2)
    print(
        f"  biased judge  -> winner={biased.winner}  consistent={biased.consistent}   (always said 'A')"
    )
    note(
        "Models favour the answer shown FIRST. Ask twice with the order swapped; if the verdict flips,"
    )
    note("the judge told you about its habits, not about the answers. Count those as ties.")

    step("4. What the judge costs and how it varies")
    note(
        "Every judgement is a model call: judge on a sample, or use a cheaper model AFTER calibrating it."
    )
    note(
        "You cannot pin sampling (no temperature on current models), so run the judge twice on the same"
    )
    note("items sometimes: if it disagrees with itself, the rubric is too loose.")
    note("Do not let a model grade its own output with the same prompt. Self-preference is real.")


if __name__ == "__main__":
    run(main)
