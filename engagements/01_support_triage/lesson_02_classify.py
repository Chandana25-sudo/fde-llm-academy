"""Lesson 2 -- structured classification: ticket in, validated ``Triage`` object out.

    uv run python engagements/01_support_triage/lesson_02_classify.py

REFERENCE DEMO: this lesson runs the finished functions from ``solutions.py`` so you can see the
behaviour you are building in exercises 3 and 12. (Try the exercises first; peek here after.)
Offline it replays a scripted stand-in model; live it calls the real API (a few cents at most).
"""

import solutions as impl
from triage_kit import TICKETS_PATH, TriageError, cost_usd, offline_model

from academy.fakes import FakeAnthropic
from academy.runner import header, lesson_client, note, run, show, step


def main() -> None:
    header("Lesson 2 - Classify a ticket", "client.messages.parse(..., output_format=Triage)")
    tickets = impl.load_tickets(TICKETS_PATH)
    by_id = {t.id: t for t in tickets}
    client = lesson_client([offline_model(tickets)] * 8)

    step("What the model actually receives for T-1040 (the hostile one)")
    prompt = impl.build_ticket_prompt(by_id["T-1040"])
    print(prompt)
    note(
        "Their '</ticket>' was escaped, so they cannot close our data block. Our reminder comes last."
    )

    step("Classify three tickets")
    for ticket_id in ("T-1001", "T-1010", "T-1036"):
        ticket = by_id[ticket_id]
        call = impl.classify_ticket(client, impl.build_ticket_prompt(ticket))
        t = call.value
        print(
            f"{ticket_id}  {ticket.subject[:38]:<38} -> {t.category}/{t.priority}/{t.sentiment}"
            f"  needs_human={t.needs_human}"
        )
        print(f"        summary: {t.summary}")

    step("Always keep the usage: tokens -> dollars")
    show("usage of the last call", call.usage)
    print(f"cost of that call: ${cost_usd(call.usage, call.model):.6f} on {call.model}")
    note(
        "Offline the usage numbers are fake. Live, a triage call is roughly 1k tokens in / 100 out."
    )

    step("When the model returns something that is not a Triage")
    broken = FakeAnthropic(['{"category": "refund", "priority": "asap"}'])  # deliberately wrong
    try:
        impl.classify_ticket(broken, "anything")
    except TriageError as exc:
        print(f"TriageError: {exc}")
    note(
        "The handler (stage 6) catches this and routes the ticket to a human: fail SAFE, not silent."
    )


if __name__ == "__main__":
    run(main)
