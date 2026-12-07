"""Lesson 5 -- the whole pipeline on a handful of tickets, plus the cost arithmetic.

    uv run python engagements/01_support_triage/lesson_05_end_to_end.py

REFERENCE DEMO (runs ``solutions.py``; build exercises 14-15 first). Eight tickets go through
``handle_ticket``. Watch the three routes -- escalate, draft, manual -- and which ones cost money.
Offline token counts are fake; the monthly projection at the end uses stated, realistic assumptions.
"""

import solutions as impl
from triage_kit import PRICES, TICKETS_PATH, load_kb, offline_model

from academy import config
from academy.runner import header, lesson_client, note, run, step

DEMO_IDS = ["T-1017", "T-1024", "T-1006", "T-1011", "T-1036", "T-1040", "T-1008", "T-1010"]

# Planning assumptions (measure your own with UsageLog once you have live traffic):
TICKETS_PER_MONTH = 18_000
SHARE_REACHING_DRAFT = 0.60  # the rest are escalated or have no KB match
CLASSIFY_TOKENS = (900, 90)  # (input, output) per call, thinking included
DRAFT_TOKENS = (2_200, 320)


def monthly(classify_model: str, draft_model: str) -> float:
    def per_call(model: str, tokens: tuple[int, int]) -> float:
        price_in, price_out = PRICES[model]
        return (tokens[0] * price_in + tokens[1] * price_out) / 1e6

    classify = per_call(classify_model, CLASSIFY_TOKENS) * TICKETS_PER_MONTH
    draft = per_call(draft_model, DRAFT_TOKENS) * TICKETS_PER_MONTH * SHARE_REACHING_DRAFT
    return classify + draft


def main() -> None:
    header("Lesson 5 - End to end", "handle_ticket() on eight tickets, with a usage log.")
    tickets = impl.load_tickets(TICKETS_PATH)
    kb = load_kb()
    client = lesson_client([offline_model(tickets)] * 30)
    log = impl.UsageLog()

    step("Run the pipeline")
    print(f"{'ticket':<8}{'route':<10}{'category':<16}{'api calls':<10}reasons")
    raw_by_id = {t.id: t.model_dump(exclude={"label"}) for t in tickets}
    for ticket_id in DEMO_IDS:
        before = len(log.rows)
        out = impl.handle_ticket(client, raw_by_id[ticket_id], kb, log=log)
        category = out.triage.category if out.triage else "-"
        print(
            f"{ticket_id:<8}{out.route:<10}{category:<16}{len(log.rows) - before:<10}{out.reasons or ''}"
        )
        extras = []
        if out.redactions:
            extras.append(f"redacted {out.redactions}")
        if out.injection_flags:
            extras.append(f"injection tripwires {out.injection_flags}")
        if extras:
            print(f"        ({'; '.join(extras)})")
    note(
        "Escalated tickets cost ONE cheap call. Only grounded, routine tickets reach the draft model."
    )

    step("What the usage log says (offline numbers are fake)")
    for stage, row in log.by_stage().items():
        print(
            f"  {stage:<9} calls={int(row['calls'])}  in={int(row['input_tokens'])}  out={int(row['output_tokens'])}"
        )

    step(f"The number the customer asks for: {TICKETS_PER_MONTH:,} tickets a month")
    print(
        f"assumptions: classify {CLASSIFY_TOKENS[0]} in / {CLASSIFY_TOKENS[1]} out tokens; "
        f"draft {DRAFT_TOKENS[0]} in / {DRAFT_TOKENS[1]} out; {SHARE_REACHING_DRAFT:.0%} reach a draft\n"
    )
    for label, c_model, d_model in (
        ("Haiku classify + Sonnet draft (our design)", config.HAIKU, config.SONNET),
        ("Sonnet for everything", config.SONNET, config.SONNET),
        ("Opus for everything", config.OPUS, config.OPUS),
    ):
        cost = monthly(c_model, d_model)
        print(
            f"  {label:<44} ${cost:>8,.2f} / month   (${cost / TICKETS_PER_MONTH:.4f} per ticket)"
        )
    note(
        "Choosing the model per step is a ~3x lever here (ours vs Opus for everything). Prompt caching (module 12) is the next one."
    )


if __name__ == "__main__":
    run(main)
