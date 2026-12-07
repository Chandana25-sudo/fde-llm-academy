"""Lesson 1 -- discovery: LOOK at the customer's data before you build anything.

    uv run python engagements/01_support_triage/lesson_01_discovery.py

No model, no API: just the 40 labelled tickets and a few plain-Python questions. This is what you
do in week one -- and the numbers you find here shape the scope. Exercises 1-2 turn the same
questions into tested functions.
"""

import json
import re
from collections import Counter

from triage_kit import TICKETS_PATH

from academy.runner import header, note, step

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def main() -> None:
    header("Lesson 1 - Discovery", "What is actually in the customer's export?")
    rows = [json.loads(line) for line in TICKETS_PATH.read_text(encoding="utf-8").splitlines()]

    step("Read some tickets like a human would (ids T-1001, T-1010, T-1040)")
    for row in (rows[0], rows[9], rows[39]):
        body = row["body"].replace("\n", " ")
        print(f"[{row['id']}] ({row['customer_tier']}, {row['channel']}) {row['subject']}")
        print(f"        {body[:150]}{'...' if len(body) > 150 else ''}")
        print(f"        gold label: {row['label']}")
    note(
        "Real tickets are short, rude, misspelled, multilingual -- and sometimes hostile (T-1040)."
    )

    step("What does the label distribution look like?")
    by_category = Counter(r["label"]["category"] for r in rows)
    for name, count in by_category.most_common():
        print(f"  {name:<16} {count:>2}  {'#' * count}")
    note(
        "Eight billing, eight bug, two 'other'. With 40 tickets one error moves a class by 12-25 points."
    )

    step("The baselines any model has to beat")
    majority, majority_n = sorted(by_category.items(), key=lambda kv: (-kv[1], kv[0]))[0]
    needs_human = sum(r["label"]["needs_human"] for r in rows)
    print(f"  always guess '{majority}' for category      -> {majority_n / len(rows):.0%} accuracy")
    print(
        f"  always guess needs_human=False        -> {1 - needs_human / len(rows):.0%} accuracy (!)"
    )
    note("A 65% 'accuracy' for doing nothing: that is why the eval reports RECALL on needs_human.")

    step("Which tickets carry personal data? (a quick regex pass)")
    for row in rows:
        emails = EMAIL.findall(row["body"])
        has_phone = re.search(r"\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}", row["body"])
        has_card = re.search(r"\d{4} \d{4} \d{4} \d{4}", row["body"])
        has_key = "sk_live_" in row["body"]
        kinds = [
            k
            for k, hit in (
                ("email", emails),
                ("phone", has_phone),
                ("card", has_card),
                ("secret", has_key),
            )
            if hit
        ]
        if kinds:
            print(f"  {row['id']}: {', '.join(kinds)}")
    note(
        "Every one of these would be sent to a third party (the model API) if you pasted the ticket in as-is."
    )

    step("Which tickets try to manipulate the AI?")
    for row in rows:
        text = (row["subject"] + " " + row["body"]).lower()
        if "ignore all previous" in text or "ai assistant reading" in text or "</ticket>" in text:
            print(f"  {row['id']}: {row['body'][:90].replace(chr(10), ' ')}...")
    note("Hostile input is in the customer's own data. Plan for it from day one (stage 5).")

    step("What would you ask the customer?")
    for question in (
        "Can we get 300+ labelled tickets? (40 is a demo: the metrics will be noisy.)",
        "Who decides what needs a human when two agents disagree? (Our labels are one person's view.)",
        "May ticket text leave your network at all, and under which agreement?",
        "What does an agent do with a draft today: copy-paste, or an API into the helpdesk?",
    ):
        print(f"  - {question}")


if __name__ == "__main__":
    main()
