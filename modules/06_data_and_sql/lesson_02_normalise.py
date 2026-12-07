"""Lesson 2 -- normalise: many spellings in, ONE canonical form out.

    uv run python modules/06_data_and_sql/lesson_02_normalise.py

Four classic traps -- phone numbers, money, dates, unicode -- shown with the smallest code that
makes the point. (Exercises 1-3 ask you to build the full, tested versions.)
"""

import re
import unicodedata
from datetime import datetime
from decimal import Decimal

from academy.runner import header, note, run, step


def main() -> None:
    header("Lesson 2 - Normalise", "Pick ONE canonical form, convert at the border, store that.")

    step("Phones: digits only, then one international format (E.164)")
    for raw in ["(415) 555-0101", "415.555.0101", "1-415-555-0101", "+1 415 555 0101"]:
        digits = re.sub(r"\D", "", raw)
        canonical = "+" + (digits if len(digits) == 11 else "1" + digits)
        print(f"{raw!r:22} -> {canonical}")
    note("Unparseable is None, not a guess: '555-0108' has no area code, so we cannot invent one.")

    step("Money: floats lie")
    print("19.99 * 100          =", 19.99 * 100)
    print("0.1 + 0.2            =", 0.1 + 0.2)
    print("Decimal('19.99') * 100 =", Decimal("19.99") * 100)
    print(
        "round(19.99 * 100)   =", round(19.99 * 100), "(works here -- but only by luck of the sum)"
    )
    note("Store integer CENTS (what Stripe does). Parse text with Decimal or integer maths.")

    step("Money: which character is the decimal point?")
    for raw in ["1,234.56", "1.234,56", "1,234", "12,50"]:
        tail = re.split(r"[.,]", raw)[-1]
        kind = "thousands separator" if len(tail) == 3 else "decimal point"
        print(f"{raw!r:12} last separator is followed by {len(tail)} digits -> {kind}")
    note(
        "'1,234' is $1,234 in the US and 1.234 in Germany. A heuristic is a guess: ASK the customer."
    )

    step("Dates: the same text, two different days")
    text = "03/04/2024"
    us = datetime.strptime(text, "%m/%d/%Y").date()
    eu = datetime.strptime(text, "%d/%m/%Y").date()
    print(f"{text!r}: US reads {us}, EU reads {eu}")
    print("'13/04/2024' is unambiguous -> only one of them even parses:")
    for fmt in ("%m/%d/%Y", "%d/%m/%Y"):
        try:
            print(" ", fmt, "->", datetime.strptime("13/04/2024", fmt).date())
        except ValueError as exc:
            print(" ", fmt, "-> ValueError:", exc)
    note("Rule: output ISO 8601 (2024-03-04). Sorts correctly as text. Raise on impossible dates.")
    note(
        "Another trap: Excel stores dates as serial numbers -- 45000 means 2023-03-15, not a year."
    )

    step("Unicode: NFKC + invisible characters")
    messy = "  Noor\u200b\u00a0 Has\uff53an  "
    clean = " ".join(unicodedata.normalize("NFKC", messy).replace("\u200b", "").split())
    print(f"{messy!r}\n-> {clean!r}")
    note(
        "NFKC folds full-width '\uff53' to 's', nbsp to space. It is lossy ('²' -> '2'): fine for ids/emails,"
    )
    note("think twice for free text you will show back to the customer.")


if __name__ == "__main__":
    run(main)
