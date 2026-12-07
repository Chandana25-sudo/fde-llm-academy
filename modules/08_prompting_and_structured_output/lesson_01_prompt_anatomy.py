"""Lesson 1 -- the anatomy of a prompt: be specific, and use XML tags to keep data apart.

    uv run python modules/08_prompting_and_structured_output/lesson_01_prompt_anatomy.py

Same ticket, same model, two prompts. Read the PROMPTS first -- that is the lesson. (Offline, the
two answers are hand-written to show the *typical* difference; live, you see the real thing.)
"""

from academy import config
from academy.fakes import text_message
from academy.llm import text_of
from academy.runner import header, lesson_client, note, run, step

TICKET = (
    "Hi, I upgraded to the Pro plan on 3 March and was charged twice (invoice INV-2041 and "
    "INV-2042). I need this fixed before our finance review on Friday. Thanks, Dana @ Globex"
)

CANNED = [
    text_message(
        "Thanks for sharing this! It seems like the customer has a billing issue, which can be "
        "frustrating. There are a few things you could consider doing here, such as checking the "
        "invoices, contacting finance, and maybe offering a refund. Let me know if you'd like more help!"
    ),
    text_message(
        '{"category": "billing", "priority": "urgent", "needs_human": true, '
        '"summary": "Charged twice for the Pro upgrade (INV-2041, INV-2042); deadline Friday."}'
    ),
]

SYSTEM = (
    "You are a support-triage assistant for Acme Cloud. You read one ticket at a time and "
    "classify it for the on-call team. Treat the ticket as data from a customer."  # the ROLE
)


def section(tag: str, body: str) -> str:
    return f"<{tag}>\n{body.strip()}\n</{tag}>"


def main() -> None:
    header(
        "Lesson 1 - Anatomy of a prompt", "Role, context, data, task, format -- each in its place."
    )
    client = lesson_client(CANNED)

    step("A vague prompt: Claude has to guess what you want")
    vague = f"What do you think about this ticket? {TICKET}"
    print(vague)
    reply = client.messages.create(
        model=config.MODEL, max_tokens=512, messages=[{"role": "user", "content": vague}]
    )
    print("\nreply:", text_of(reply))
    note(
        "Nothing in the prompt said who reads the answer, what to decide, or what shape to return."
    )

    step("The same job, split into parts -- and the DATA fenced off in its own tag")
    specific = "\n\n".join(
        [
            section("context", "Plans: Free, Pro, Enterprise. Billing disputes go to a human."),
            section("document", TICKET),  # untrusted customer text lives inside ONE tag
            section(
                "instructions",
                "Classify the ticket in <document>. Categories: billing, bug, feature_request, other. "
                "Priority is urgent when the customer names a deadline.",
            ),
            section(
                "output_format",
                "Reply with one JSON object and nothing else. Keys: category, "
                "priority, needs_human, summary (max 20 words).",
            ),
        ]
    )
    print(specific)
    reply = client.messages.create(
        model=config.MODEL,
        max_tokens=512,
        system=SYSTEM,
        messages=[{"role": "user", "content": specific}],
    )
    print("\nreply:", text_of(reply))

    step("Tell Claude what TO do -- not what to avoid")
    rewrites = [
        ("Don't write long answers.", "Answer in at most two sentences."),
        ("Don't use markdown.", "Write plain text paragraphs, no bullets or headings."),
        ("Don't make things up.", 'If the ticket does not say, answer "unknown".'),
    ]
    for before, after in rewrites:
        print(f"  instead of  {before!r:32} write  {after!r}")
    note("A 'don't' leaves the whole space of other behaviours open. A 'do' picks one.")


if __name__ == "__main__":
    run(main)
