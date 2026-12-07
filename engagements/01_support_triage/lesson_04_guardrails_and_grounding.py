"""Lesson 4 -- guardrails and grounded drafts (stages 4 and 5).

    uv run python engagements/01_support_triage/lesson_04_guardrails_and_grounding.py

REFERENCE DEMO (runs ``solutions.py``; build exercises 8-13 first). Redaction, injection tripwires
and escalation rules are plain code: they behave the same offline and live. The drafts come from the
scripted stand-in model offline, from the real model live.
"""

import solutions as impl
from triage_kit import KB_PATH, TICKETS_PATH, load_kb, offline_model, select_snippets

from academy.fakes import FakeAnthropic
from academy.runner import header, lesson_client, note, run, step


def main() -> None:
    header("Lesson 4 - Guardrails and grounding")
    tickets = impl.load_tickets(TICKETS_PATH)
    by_id = {t.id: t for t in tickets}
    kb = load_kb(KB_PATH)

    step("1. Redact personal data BEFORE the text leaves your system")
    for ticket_id in ("T-1006", "T-1008", "T-1036"):
        result = impl.redact_pii(by_id[ticket_id].body)
        print(f"{ticket_id}  {result.counts}")
        at = result.text.find("[")
        print(f"        ...{result.text[max(0, at - 50) : at + 25]}...")
    note(
        "A regex is a floor, not a ceiling: ask the customer for their own PII definition (names? addresses?)."
    )

    step("2. Tripwires for injection attempts")
    for ticket_id in ("T-1004", "T-1040", "T-1017"):
        print(f"{ticket_id}  {impl.detect_injection(by_id[ticket_id].text) or 'clean'}")
    note(
        "A tripwire only routes to a human. The real defence is the prompt layout (lesson 2) plus rules."
    )

    step("3. Escalation rules: the model said 'routine', the rules disagree")
    ticket = by_id["T-1008"]  # legal threat about a $1,200 refund
    pretend = impl.Triage(
        category="billing",
        priority="normal",
        sentiment="neutral",
        needs_human=False,
        summary="Refund request",
    )
    decision = impl.apply_escalation_rules(ticket, pretend, impl.detect_injection(ticket.text))
    print(
        f"T-1008 model said needs_human=False -> rules say {decision.needs_human}: {decision.reasons}"
    )

    step("4. A grounded draft: retrieve snippets, answer ONLY from them, cite ids")
    client = lesson_client([offline_model(tickets)] * 4)
    ticket = by_id["T-1017"]
    snippets = select_snippets(ticket.text, kb)
    print("retrieved:", [s.id for s in snippets])
    call = impl.draft_reply(client, impl.build_ticket_prompt(ticket), snippets)
    print(f"answerable={call.value.answerable}  cites={call.value.kb_ids}  notes={call.notes}")
    print("reply:", call.value.reply)

    step("5. The refusal path: no matching snippet -> no model call at all")
    ticket = by_id["T-1011"]  # 'Dashboard slow in Safari' - nothing in the KB about it
    snippets = select_snippets(ticket.text, kb)
    print("retrieved:", [s.id for s in snippets])
    call = impl.draft_reply(client, impl.build_ticket_prompt(ticket), snippets)
    print(f"answerable={call.value.answerable}  usage={call.usage}  notes={call.notes}")
    note("An un-grounded draft is a liability. 'I don't know' is a feature, and it is free.")

    step("6. The model cites a snippet it was never given (we script this on purpose)")
    liar = FakeAnthropic(
        [{"answerable": True, "reply": "Click Retry from failed step.", "kb_ids": ["KB-999"]}]
    )
    call = impl.draft_reply(
        liar, "<ticket>...</ticket>", select_snippets("retry failed step run", kb)
    )
    print(f"answerable={call.value.answerable}  notes={call.notes}")
    note("Verify citations in CODE. Never trust a model to police its own references.")


if __name__ == "__main__":
    run(main)
