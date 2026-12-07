"""Lesson 2 -- few-shot examples, prompt templates, and golden inputs (prompts are code).

    uv run python modules/08_prompting_and_structured_output/lesson_02_few_shot_and_templates.py

You will see: a versioned template with a fingerprint, examples rendered into it, and a tiny
regression suite that runs the prompt against inputs whose answers you already know.
"""

import hashlib
import re

from rich.table import Table

from academy import config
from academy.fakes import text_message
from academy.llm import text_of
from academy.runner import console, header, lesson_client, note, run, step

NAME, VERSION = "ticket-category", "2"
TEMPLATE = """\
Classify the support ticket into ONE category: billing, bug, feature_request, other.
Answer with the category only.

<examples>
{{examples}}
</examples>

<document>
{{ticket}}
</document>"""

EXAMPLES = [
    ("I was charged twice this month", "billing"),
    ("The export button crashes the app", "bug"),
    ("Could you add dark mode?", "feature_request"),
]

# (ticket, the category a human decided is right) -- your "golden" inputs
GOLDEN = [
    ("My invoice shows the wrong VAT number", "billing"),
    ("Login page shows a blank screen on Safari", "bug"),
    ("Please support single sign-on with Okta", "feature_request"),
    ("What are your office hours?", "other"),
]
CANNED = [
    text_message(x) for x in ("billing", "bug", "feature_request", "billing")
]  # last one is WRONG


def render(template: str, **values: str) -> str:
    return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], template)  # one pass


def fingerprint(template: str) -> str:
    return hashlib.sha256(template.encode()).hexdigest()[:8]


def main() -> None:
    header("Lesson 2 - Few-shot, templates, golden inputs")
    client = lesson_client(CANNED)

    step("A prompt with a name, a version and a fingerprint")
    print(f"prompt id: {NAME}@{VERSION}#{fingerprint(TEMPLATE)}")
    note(
        "Log this next to every model call. 'Quality dropped on Tuesday' becomes 'v2#a1b2 shipped Tuesday'."
    )

    step("Few-shot: show the pattern instead of describing it")
    shots = "\n".join(
        f"<example><input>{i}</input><output>{o}</output></example>" for i, o in EXAMPLES
    )
    print(shots)
    note(
        "3-5 diverse examples beat one long explanation. Cover the edge cases, not just the easy ones."
    )

    step("Run the golden inputs through the template")
    table = Table("ticket", "expected", "got", "")
    failures = 0
    for ticket, expected in GOLDEN:
        prompt = render(TEMPLATE, examples=shots, ticket=ticket)
        reply = client.messages.create(
            model=config.MODEL, max_tokens=64, messages=[{"role": "user", "content": prompt}]
        )
        got = text_of(reply).strip().lower()
        failures += got != expected
        table.add_row(ticket, expected, got, "[green]ok[/]" if got == expected else "[red]FAIL[/]")
    console.print(table)
    print(f"{len(GOLDEN) - failures}/{len(GOLDEN)} golden inputs pass for {NAME}@{VERSION}")
    if failures:
        note(
            "A FAIL here is a regression caught BEFORE the customer saw it (offline, one is planted)."
        )

    note(
        "Change the wording -> bump VERSION -> re-run the goldens -> only then ship. That is a prompt PR."
    )
    note("This suite is also a mini-eval. Module 11 grows it into a real one.")


if __name__ == "__main__":
    run(main)
