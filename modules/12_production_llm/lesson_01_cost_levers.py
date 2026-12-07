"""Lesson 1 -- where the money goes, and the first levers: measure, route, trim.

    uv run python modules/12_production_llm/lesson_01_cost_levers.py

No API key needed. Everything here is arithmetic on ``usage`` objects -- the same arithmetic you
will do on a customer call when finance asks "why did the bill triple?".
"""

from rich.table import Table

from academy import config
from academy.fakes import text_message
from academy.runner import console, header, lesson_client, note, run, step

# $ per million tokens (input, output). Prices change: confirm on the pricing page before quoting.
PRICE = {
    config.OPUS: (4.00, 20.00),
    config.SONNET: (2.00, 10.00),
    config.HAIKU: (0.10, 0.50),
}

CANNED = [
    text_message("billing", input_tokens=214, output_tokens=3),  # a 1-word classification
]

LONG_DOCUMENT = "Acme master services agreement. " * 4_000  # ~128k characters of fake contract


def dollars(model: str, input_tokens: int, output_tokens: int) -> float:
    p_in, p_out = PRICE[model]
    return (input_tokens * p_in + output_tokens * p_out) / 1_000_000


def main() -> None:
    header("Lesson 1 - Cost levers", "Measure what a call costs, then pull the cheap levers first.")
    client = lesson_client(CANNED)

    # ------------------------------------------------------------------------------------ 1
    step("1. The same support ticket (2,000 tokens in, 500 out) on each model, at 50,000 calls/day")
    table = Table("model", "per call", "per day", "per month")
    for model in (config.OPUS, config.SONNET, config.HAIKU):
        one = dollars(model, 2_000, 500)
        table.add_row(model, f"${one:.5f}", f"${one * 50_000:,.0f}", f"${one * 50_000 * 30:,.0f}")
    console.print(table)
    note("Same tokens, a ~40x spread. The model you pick is the biggest line on the bill.")

    # ------------------------------------------------------------------------------------ 2
    step("2. Routing: not every call needs the best model")
    mix = [  # (kind, share of traffic, model that passed OUR eval for that kind)
        ("classify ticket", 0.70, config.HAIKU),
        ("draft a reply", 0.25, config.SONNET),
        ("hard escalation", 0.05, config.OPUS),
    ]
    all_opus = dollars(config.OPUS, 2_000, 500) * 50_000
    routed = sum(share * dollars(model, 2_000, 500) * 50_000 for _, share, model in mix)
    for kind, share, model in mix:
        console.print(f"  {share:>4.0%}  {kind:<16} -> {model}")
    console.print(f"  all on Opus: ${all_opus:,.0f}/day   routed: ${routed:,.0f}/day")
    note(
        "'Passed OUR eval' is the key phrase: routing is a measured decision (module 11), not a hunch."
    )

    # ------------------------------------------------------------------------------------ 3
    step("3. Trim: count tokens BEFORE you send something huge")
    counted = client.messages.count_tokens(
        model=config.SONNET, messages=[{"role": "user", "content": LONG_DOCUMENT}]
    )
    est = dollars(config.SONNET, counted.input_tokens, 0)
    console.print(
        f"  count_tokens says {counted.input_tokens:,} input tokens  ~ ${est:.4f} per call"
    )
    console.print(
        "  budget rule: if one call may cost more than $0.25, summarise first or ask a human"
    )
    note(
        "count_tokens is free and fast. Offline it is a rough estimate; live it is exact for the model."
    )

    # ------------------------------------------------------------------------------------ 4
    step(
        "4. Trim: a classifier needs a small max_tokens and low effort -- but not a TINY max_tokens"
    )
    reply = client.messages.create(
        model=config.HAIKU,
        max_tokens=256,  # thinking tokens count against this, so 16 could cut the answer off
        output_config={"effort": "low"},
        system="Reply with one word: billing, shipping or other.",
        messages=[{"role": "user", "content": "Where is my parcel? It was due Monday."}],
    )
    u = reply.usage
    cost = dollars(config.HAIKU, u.input_tokens, u.output_tokens)
    console.print(f"  usage: {u.input_tokens} in / {u.output_tokens} out  ->  ${cost:.7f} per call")
    note(
        "Hard-won rule: cap max_tokens near what you need, but leave room for thinking (module 07)."
    )

    # ------------------------------------------------------------------------------------ 5
    step("5. Batch: work nobody is waiting for costs half")
    nightly = 20_000  # eval cases + backfill, run every night
    live = nightly * dollars(config.SONNET, 1_500, 300)
    console.print(
        f"  {nightly:,} calls on Sonnet: live ${live:,.2f}   batch ${live * 0.5:,.2f}  (50% off)"
    )
    note("Lesson 2 shows the Batch API itself. First question to ask: can the user wait an hour?")


if __name__ == "__main__":
    run(main)
