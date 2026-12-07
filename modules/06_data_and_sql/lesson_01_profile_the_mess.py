"""Lesson 1 -- look at the mess BEFORE you clean it.

    uv run python modules/06_data_and_sql/lesson_01_profile_the_mess.py

Fixing data you have not looked at is how you "fix" the wrong thing. This lesson reads the sample
customer export and profiles it: encoding, headers, invisible characters, and the SHAPES of a
column. No Claude, no network -- just the standard library.
"""

import csv
import json
import unicodedata
from collections import Counter
from pathlib import Path

from academy.runner import header, note, run, show, step

DATA = Path(__file__).parent / "data" / "customers_raw.csv"


def shape(value: str) -> str:
    """Digits -> 9, letters -> a, everything else kept: '(415) 555-0101' -> '(999) 999-9999'."""
    return "".join("9" if c.isdigit() else "a" if c.isalpha() else c for c in value)


def main() -> None:
    header("Lesson 1 - Profile the mess", f"Reading {DATA.relative_to(DATA.parents[2])}")

    step("The first bytes of the file")
    raw = DATA.read_bytes()
    print("first 24 bytes :", raw[:24])
    print(
        "has a BOM      :", raw.startswith(b"\xef\xbb\xbf"), "   CRLF line endings:", b"\r\n" in raw
    )
    note("A spreadsheet export starts with a BOM and ends lines with \\r\\n. Open it with")
    note("encoding='utf-8-sig' and newline='' or your first header becomes '\\ufeffCustomer ID'.")

    step("Read it with the csv module (never line.split(','): quotes can hide commas)")
    with DATA.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    print("columns :", list(rows[0]))
    print("rows    :", len(rows))
    show("one row, as repr() sees it", rows[1])
    note("repr() shows what print() hides: runs of spaces, '\\u00a0' (non-breaking), lone accents.")

    step("The ragged row: DictReader fills short rows with None")
    ragged = next(r for r in rows if r["Customer ID"] == "C-1013")
    print(ragged)
    note(
        "A missing cell is None, not ''. Code that calls .strip() on it crashes. Cleaners must cope."
    )

    step("Profile the Phone column by SHAPE")
    shapes = Counter(shape(r["Phone"] or "") for r in rows)
    for pattern, n in shapes.most_common():
        print(f"{n:>2}  {pattern!r}")
    note(f"{len(shapes)} shapes for ONE column. Profile first, then write a rule per shape.")

    step("Same-looking text that is not the same text")
    names = [r["Full Name"] for r in rows]
    sneaky = [
        n
        for n in names
        if any(unicodedata.category(c) in ("Cf", "Zs", "Mn") and c != " " for c in n)
    ]
    for name in sneaky:
        marks = [
            f"U+{ord(c):04X} {unicodedata.name(c)}"
            for c in name
            if not c.isascii() or c == "\u200b"
        ]
        print(f"{name!r:28} -> {marks}")
    composed, decomposed = "Zo\u00eb", "Zoe\u0308"  # one 'ë' vs 'e' + a combining diaeresis
    print(f"\n{composed!r} == {decomposed!r} ? {composed == decomposed}   (both print as Zoë)")
    normalised = unicodedata.normalize("NFC", decomposed)
    print(f"after NFC: {normalised == composed}")
    note("TS analogy: 'ë'.normalize('NFC'). Two customers who 'look identical' fail a == join.")

    step("JSON is not tidier: profile the orders file by TYPE and by repeated id")
    orders = json.loads((DATA.parent / "orders_raw.json").read_text(encoding="utf-8"))
    print("amount types :", dict(Counter(type(o["amount"]).__name__ for o in orders)))
    print("status values:", sorted({o["status"] for o in orders}))
    ids = Counter(o["id"] for o in orders)
    print(
        "replayed ids :",
        [i for i, n in ids.items() if n > 1],
        "  unknown customers:",
        [o["customer"] for o in orders if o["customer"] == "C-9999"],
    )
    note("One field, five types (str, int, float, dict, None). 'PAID ' has a trailing space.")
    note("Event feeds replay: the same order id can arrive twice, so loads must cope.")

    step("Duplicates hiding behind case and spaces")
    emails = Counter((r["E-mail"] or "").strip().lower() for r in rows)
    print({email: n for email, n in emails.items() if n > 1 and email})
    note("Lesson 2 normalises the values; exercises 4-5 clean and dedupe the whole export.")


if __name__ == "__main__":
    run(main)
