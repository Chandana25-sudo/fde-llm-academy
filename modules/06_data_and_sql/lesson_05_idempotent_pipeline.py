"""Lesson 5 -- the whole pipeline, end to end, and why you can run it twice.

    uv run python modules/06_data_and_sql/lesson_05_idempotent_pipeline.py

raw file -> clean -> dedupe -> validate -> load -> report. The helpers here are deliberately
compact (exercises 1-8 build the careful, tested versions). Watch the NUMBERS: a pipeline that
cannot say "read 18, merged 2, rejected 6, loaded 10" is a pipeline nobody trusts.
"""

import csv
import re
import sqlite3
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError

from academy.runner import header, note, run, step

DATA = Path(__file__).parent / "data"
ALIASES = {"e_mail": "email", "full_name": "name", "customer": "customer_id"}
PLANS = {"professional": "pro", "ent": "enterprise", "trial": "free"}


class Customer(BaseModel):
    customer_id: str = Field(pattern=r"^C-\d{4,}$")
    name: str = Field(min_length=1)
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    phone: str | None = None
    signup_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    plan: Literal["free", "pro", "enterprise"]
    arr_cents: int = Field(default=0, ge=0)


# ---- transform: small, pure helpers --------------------------------------------------------
def text(value: Any) -> str:
    folded = unicodedata.normalize("NFKC", str(value or "")).replace("\N{ZERO WIDTH SPACE}", "")
    return " ".join(folded.split())


def money(value: Any) -> int | None:
    """'$1,234.56' / '1.234,56 EUR' / '(500.00)' -> cents. Last separator + 1-2 digits = decimals."""
    raw = text(value)
    digits = re.sub(r"[^\d.,]", "", raw)
    match = re.fullmatch(r"(.*?)[.,](\d{1,2})", digits)
    whole, fraction = (
        (re.sub(r"\D", "", match[1]), match[2]) if match else (re.sub(r"\D", "", digits), "")
    )
    if not whole:
        return None
    cents = int(whole) * 100 + int(fraction.ljust(2, "0") or 0)
    return -cents if "(" in raw or raw.startswith("-") else cents


DATE_FORMATS = ("%m/%d/%Y", "%d %b %Y", "%b %d, %Y")


def day(value: Any) -> str | None:
    """ISO text first, then a few known formats; None if nothing fits (validation decides)."""
    value = text(value)
    try:
        return datetime.fromisoformat(value).date().isoformat()
    except ValueError:
        pass
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def clean(raw: dict) -> dict:
    fields: dict[str, str] = {}
    for key, value in raw.items():
        if key:  # DictReader files overflow cells under the key None
            name = re.sub(r"\W+", "_", key.lower()).strip("_")
            fields[ALIASES.get(name, name)] = text(value)
    digits = re.sub(r"\D", "", re.split("ext", fields.get("phone", ""))[0])
    plan = fields.get("plan", "").lower()
    return {
        "customer_id": fields.get("customer_id", "").upper() or None,
        "name": fields.get("name") or None,
        "email": fields.get("email", "").lower() or None,
        "phone": f"+1{digits[-10:]}" if len(digits) in (10, 11) else None,
        "signup_date": day(fields.get("signup_date")),
        "plan": PLANS.get(plan, plan),
        "arr_cents": money(fields.get("arr")),
    }


# ---- load: an upsert that is a true no-op when nothing changed -----------------------------
UPSERT = """
INSERT INTO customers VALUES (:customer_id, :name, :email, :phone, :signup_date, :plan, :arr_cents)
ON CONFLICT (customer_id) DO UPDATE SET
    name = excluded.name, email = excluded.email, phone = excluded.phone,
    signup_date = excluded.signup_date, plan = excluded.plan, arr_cents = excluded.arr_cents
WHERE (name, email, phone, signup_date, plan, arr_cents) IS NOT
      (excluded.name, excluded.email, excluded.phone, excluded.signup_date, excluded.plan, excluded.arr_cents)
"""


def load(db: sqlite3.Connection, rows: list[dict]) -> int:
    with db:  # one transaction: all of it or none of it
        return sum(db.execute(UPSERT, row).rowcount for row in rows)


def main() -> None:
    header("Lesson 5 - An idempotent pipeline")
    db = sqlite3.connect(":memory:")
    db.execute(
        """CREATE TABLE customers (customer_id TEXT PRIMARY KEY, name TEXT NOT NULL,
           email TEXT NOT NULL UNIQUE, phone TEXT, signup_date TEXT NOT NULL,
           plan TEXT NOT NULL, arr_cents INTEGER NOT NULL DEFAULT 0)"""
    )

    step("Extract: read the raw export untouched (raw data is never edited in place)")
    with (DATA / "customers_raw.csv").open(encoding="utf-8-sig", newline="") as handle:
        raw = list(csv.DictReader(handle))
    print(f"read {len(raw)} rows")

    step("Transform: clean every row, then merge rows that share an email")
    cleaned = [clean(row) for row in raw]
    survivors: dict[str, dict] = {}
    for row in cleaned:
        key = row["email"] or f"no-email-{row['customer_id']}"  # no key = never merged
        filled = sum(v is not None for v in row.values())
        if key not in survivors or filled > sum(v is not None for v in survivors[key].values()):
            survivors[key] = row  # the most complete duplicate survives
    merged = len(cleaned) - len(survivors)
    print(f"merged {merged} duplicate rows -> {len(survivors)} left")

    step("Validate: split into accepted and quarantined, with reasons")
    good: list[dict] = []
    rejects: list[tuple[str | None, str]] = []
    for row in survivors.values():
        try:
            good.append(Customer.model_validate(row).model_dump())
        except ValidationError as exc:
            rejects.append(
                (
                    row["customer_id"],
                    "; ".join(f"{e['loc'][0]} ({e['type']})" for e in exc.errors()),
                )
            )
    for customer_id, why in rejects:
        print(f"  REJECT {customer_id}: {why}")

    step("Load: run it THREE times")
    print("run 1 ->", load(db, good), "rows new or changed")
    print("run 2 ->", load(db, good), "rows new or changed   <- same input, nothing to do")
    good[0]["plan"] = "enterprise"  # the customer upgraded; the next export says so
    print("run 3 ->", load(db, good), "row changed")
    note("A plain INSERT would have crashed on run 2 (primary key) or silently doubled the data.")

    step("The reconciliation report")
    total = db.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    print(f"read {len(raw)} | merged {merged} | rejected {len(rejects)} | in database {total}")
    note(f"{len(raw)} = {merged} merged + {len(rejects)} rejected + {total} loaded.")
    note("Every row is accounted for. Hand the customer the reject list; do not just drop rows.")


if __name__ == "__main__":
    run(main)
