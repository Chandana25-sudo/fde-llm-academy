"""Lesson 2 -- JSON, JSONL and CSV: the three formats every customer sends you.

uv run python modules/03_files_errors_cli/lesson_02_json_jsonl_csv.py
"""

import csv
import json
import tempfile
from datetime import date
from pathlib import Path

from academy.runner import header, note, run, step


def main() -> None:
    header(
        "Lesson 2 - JSON, JSONL and CSV",
        "Parse defensively: real files are never as clean as the sample.",
    )

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)

        step("JSON: dumps/loads for strings, dump/load for files")
        customer = {
            "name": "Acme",
            "seats": 25,
            "tags": ["pro", "emea"],
            "notes": None,
            "city": "Zürich",
        }
        text = json.dumps(customer, indent=2, ensure_ascii=False, sort_keys=True)
        print(text)
        print("  round trip equal:", json.loads(text) == customer)
        note(
            "ensure_ascii=False keeps 'Zürich' readable. None <-> null, True <-> true, tuples become lists."
        )

        step("What JSON cannot hold, and what a decode error tells you")
        try:
            json.dumps({"when": date(2026, 1, 2), "ids": {1, 2}})
        except TypeError as exc:
            print("  TypeError:", exc)
        print("  fix with default=str:", json.dumps({"when": date(2026, 1, 2)}, default=str))
        try:
            json.loads('{"a": 1,}')
        except json.JSONDecodeError as exc:
            print(f"  JSONDecodeError: {exc.msg} at line {exc.lineno}, column {exc.colno}")

        step("JSONL: one JSON object per line (logs, exports, LLM batch files)")
        events = root / "events.jsonl"
        with events.open("w", encoding="utf-8") as out:
            for index in range(3):
                out.write(json.dumps({"id": index, "ok": index != 1}) + "\n")  # note the newline
        events.write_text(events.read_text(encoding="utf-8") + "{broken\n", encoding="utf-8")
        with events.open(encoding="utf-8") as handle:
            for number, line in enumerate(handle, start=1):
                try:
                    print(f"  line {number}: {json.loads(line)}")
                except json.JSONDecodeError as exc:
                    print(f"  line {number}: SKIPPED ({exc.msg})")
        note("Append-friendly and streamable: a 5 GB JSONL file is fine, a 5 GB JSON array is not.")

        step("CSV: DictReader gives every value back as a STRING")
        orders = root / "orders.csv"
        with orders.open("w", encoding="utf-8", newline="") as out:  # newline="" is required by csv
            writer = csv.DictWriter(out, fieldnames=["order_id", "customer", "total"])
            writer.writeheader()
            writer.writerow({"order_id": "A-1", "customer": 'Acme, "Inc"', "total": 12.5})
            writer.writerow({"order_id": "A-2", "customer": "Globex", "total": ""})
        print("  raw file:", orders.read_text(encoding="utf-8").splitlines())
        with orders.open(encoding="utf-8", newline="") as handle:
            rows = list(csv.DictReader(handle))
        print("  rows    :", rows)
        totals = [float(row["total"]) if row["total"] else None for row in rows]
        print("  parsed totals:", totals)
        note(
            "csv quotes commas and quotes for you. Convert types yourself; blanks are '' not None."
        )

        step("Excel's UTF-8 BOM: use utf-8-sig or your first header becomes a ghost")
        exported = root / "export.csv"
        exported.write_bytes(b"\xef\xbb\xbforder_id,total\nA-1,5\n")  # the 3 BOM bytes Excel adds
        with exported.open(encoding="utf-8", newline="") as handle:
            print("  utf-8     header:", next(csv.reader(handle)))
        with exported.open(encoding="utf-8-sig", newline="") as handle:
            print("  utf-8-sig header:", next(csv.reader(handle)))


if __name__ == "__main__":
    run(main)
