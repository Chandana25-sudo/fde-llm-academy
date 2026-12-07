"""Module 06 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare.

The shape to notice: every cleaning function is a small, pure function (string in, value out).
Pure functions are trivial to test and to re-run -- and re-running is the whole game with
customer data, because the first export is never the last one.
"""

from __future__ import annotations

import re
import sqlite3
import unicodedata
from collections.abc import Callable, Hashable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError, field_validator

# =============================================================================== GIVEN ====
# Everything between here and the first exercise is complete: read it, don't write it.

_INVISIBLE = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"))  # zero-width chars + BOM
MISSING_TOKENS = frozenset({"", "n/a", "na", "null", "none", "nan", "-", "--", "tbd", "unknown"})


def clean_text(value: object) -> str:
    """Make a messy cell comparable: NFKC-normalise, drop invisible chars, collapse whitespace.

    ``None`` becomes ``""``. NFKC folds look-alikes together (non-breaking space -> space,
    full-width ``Ａ`` -> ``A``, ``e`` + combining accent -> ``é``) so two cells that LOOK the
    same also COMPARE the same.
    """
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value)).translate(_INVISIBLE)
    return " ".join(text.split())


def is_missing(value: object) -> bool:
    """True for ``None``, blank cells and the usual "nothing here" tokens (``n/a``, ``-``, ...)."""
    return clean_text(value).lower() in MISSING_TOKENS


# Column names in the wild -> the one name we use. (Headers are normalised first: see clean_rows.)
HEADER_ALIASES = {
    "id": "customer_id",
    "cust_id": "customer_id",
    "customer": "customer_id",
    "full_name": "name",
    "customer_name": "name",
    "e_mail": "email",
    "email_address": "email",
    "mobile": "phone",
    "phone_number": "phone",
    "tel": "phone",
    "signup": "signup_date",
    "created": "signup_date",
    "created_at": "signup_date",
    "tier": "plan",
    "annual_revenue": "arr",
}
# Spellings of a plan -> the canonical plan. Anything NOT in here is left alone (lower-cased) so
# that validation can reject it loudly instead of us guessing.
PLAN_ALIASES = {
    "free": "free",
    "trial": "free",
    "pro": "pro",
    "professional": "pro",
    "ent": "enterprise",
    "enterprise": "enterprise",
}


class CustomerRecord(BaseModel):
    """The shape a customer row MUST have before it may touch the database (the zod schema)."""

    customer_id: str = Field(pattern=r"^C-\d{4,}$")
    name: str = Field(min_length=1)
    email: str
    phone: str | None = None
    signup_date: str  # ISO 8601 text, e.g. "2023-03-05" (SQLite has no date type; see README)
    plan: Literal["free", "pro", "enterprise"]
    arr_cents: int = Field(default=0, ge=0)

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str) -> str:
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value):
            raise ValueError("not an email address")
        return value

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(r"\+\d{8,15}", value):
            raise ValueError("phone must be E.164, like +14155550123")
        return value

    @field_validator("signup_date")
    @classmethod
    def check_signup_date(cls, value: str) -> str:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            raise ValueError("signup_date must look like 2023-03-05")
        date.fromisoformat(value)  # raises ValueError for 2023-02-30
        return value

    @field_validator("arr_cents", mode="before")
    @classmethod
    def blank_arr_means_zero(cls, value: object) -> object:
        return 0 if value is None else value


@dataclass(frozen=True)
class RejectedRow:
    """A row that failed validation, kept (not dropped!) together with the reasons."""

    index: int  # 0-based position in the list that was validated
    row: dict[str, Any]
    errors: list[str]  # one "field: message" string per problem


SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id  TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    email        TEXT NOT NULL UNIQUE,
    phone        TEXT,
    signup_date  TEXT NOT NULL,
    plan         TEXT NOT NULL CHECK (plan IN ('free', 'pro', 'enterprise')),
    arr_cents    INTEGER NOT NULL DEFAULT 0 CHECK (arr_cents >= 0)
);
CREATE TABLE IF NOT EXISTS orders (
    order_id      TEXT PRIMARY KEY,
    customer_id   TEXT NOT NULL REFERENCES customers (customer_id),
    order_date    TEXT NOT NULL,
    amount_cents  INTEGER NOT NULL,
    status        TEXT NOT NULL CHECK (status IN ('paid', 'refunded', 'pending'))
);
CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders (customer_id);
"""


def connect(path: str = ":memory:") -> sqlite3.Connection:
    """Open a SQLite database (in memory by default) with the schema created.

    Foreign keys are OFF by default in SQLite -- every connection has to ask for them.
    """
    conn = sqlite3.connect(path)
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def seed_orders(conn: sqlite3.Connection, rows: Iterable[tuple[str, str, str, int, str]]) -> None:
    """Insert ``(order_id, customer_id, order_date, amount_cents, status)`` tuples; skip repeats."""
    with conn:
        conn.executemany(
            "INSERT INTO orders (order_id, customer_id, order_date, amount_cents, status) "
            "VALUES (?, ?, ?, ?, ?) ON CONFLICT (order_id) DO NOTHING",
            rows,
        )


# ================================================================================ EXERCISES ====
# --------------------------------------------------------------------------- exercise 1 ----
_EXTENSION = re.compile(r"\s*(?:ext\.?|extension|x)\s*\d+\s*$", re.IGNORECASE)


def normalize_phone(raw: object) -> str | None:
    """Turn any North-American-looking phone number into E.164, or ``None`` if it isn't one."""
    if is_missing(raw):
        return None
    text = _EXTENSION.sub("", clean_text(raw))  # "... ext. 22" is not part of the number
    digits = re.sub(r"\D", "", text)
    if text.startswith("+"):  # already international: trust the country code, check the length
        return f"+{digits}" if 8 <= len(digits) <= 15 else None
    if len(digits) == 10:
        return f"+1{digits}"
    if len(digits) == 11 and digits.startswith("1"):
        return f"+{digits}"
    return None  # 7 digits ("555-0123"), words ("call after 5pm"), ... -> we refuse to guess


# --------------------------------------------------------------------------- exercise 2 ----
def parse_money(raw: object) -> int | None:
    """Parse a messy money cell into integer cents (never a float!)."""
    if isinstance(raw, bool):
        raise ValueError(f"not a money amount: {raw!r}")
    if isinstance(raw, int | float):
        # str() first: Decimal(19.99) is 19.989999..., Decimal("19.99") is exact.
        return int((Decimal(str(raw)) * 100).to_integral_value(rounding=ROUND_HALF_EVEN))
    if is_missing(raw):
        return None
    text = clean_text(raw)
    negative = (
        ("(" in text and ")" in text) or re.match(r"^\D*-", text) is not None or text.endswith("-")
    )
    stripped = re.sub(r"(?i)usd|eur|gbp|[$€£]", "", text)
    if not re.fullmatch(r"[\s\d.,()+-]*", stripped) or not re.search(r"\d", stripped):
        raise ValueError(f"not a money amount: {raw!r}")
    number = re.sub(r"[^\d.,]", "", stripped)

    separators = [i for i, ch in enumerate(number) if ch in ".,"]
    if not separators:
        whole, fraction = number, ""
    else:
        last = separators[-1]
        tail = number[last + 1 :]
        if len(tail) == 3:  # "1,234" / "1.234.567": the last separator groups thousands
            whole, fraction = re.sub(r"[.,]", "", number), ""
        elif len(tail) <= 2:  # "12.50" / "12,5" / "12.": the last separator is the decimal point
            whole, fraction = re.sub(r"[.,]", "", number[:last]), tail
        else:
            raise ValueError(f"cannot tell the decimal separator in {raw!r}")
    cents = int(whole or "0") * 100 + int(fraction.ljust(2, "0") or "0")
    return -cents if negative else cents


# --------------------------------------------------------------------------- exercise 3 ----
_DATE_FORMATS = (
    "%m/%d/%Y",  # 03/05/2023  -> US order: MONTH first
    "%m/%d/%y",  # 3/5/23
    "%d.%m.%Y",  # 05.03.2023  -> dots mean DAY first (European)
    "%Y/%m/%d",
    "%d %b %Y",  # 5 Mar 2023
    "%d %B %Y",  # 5 March 2023
    "%b %d, %Y",  # Mar 5, 2023
    "%B %d, %Y",  # March 5, 2023
    "%b %d %Y",
    "%B %d %Y",
)


def normalize_date(raw: object) -> str | None:
    """Return an ISO ``YYYY-MM-DD`` string, ``None`` for a blank cell, or raise ``ValueError``."""
    if is_missing(raw):
        return None
    text = clean_text(raw)
    try:  # ISO 8601 first: "2024-01-08", "2024-01-08T09:30:00Z", "20240108"
        return datetime.fromisoformat(text).date().isoformat()
    except ValueError:
        pass
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue
    raise ValueError(f"unrecognised date: {raw!r}")


# --------------------------------------------------------------------------- exercise 4 ----
def _or_none(parse: Callable[[str], Any], text: str) -> Any:
    """Run a parser that may raise ValueError; cleaning never raises, validation judges later."""
    try:
        return parse(text)
    except ValueError:
        return None


def clean_rows(rows: Iterable[Mapping[Any, Any]]) -> list[dict[str, Any]]:
    """Turn raw customer rows (any header spelling, any mess) into canonical dicts."""
    cleaned: list[dict[str, Any]] = []
    for raw in rows:
        fields: dict[str, str] = {}
        for key, value in raw.items():
            if not isinstance(key, str):  # csv.DictReader files overflow cells under the key None
                continue
            name = re.sub(r"[^a-z0-9]+", "_", clean_text(key).lower()).strip("_")
            fields[HEADER_ALIASES.get(name, name)] = clean_text(value)
        plan = fields.get("plan", "").lower()
        cleaned.append(
            {
                "customer_id": fields.get("customer_id", "").upper() or None,
                "name": fields.get("name") or None,
                "email": fields.get("email", "").lower() or None,
                "phone": _or_none(normalize_phone, fields.get("phone", "")),
                "signup_date": _or_none(normalize_date, fields.get("signup_date", "")),
                "plan": PLAN_ALIASES.get(plan, plan) or None,
                "arr_cents": _or_none(parse_money, fields.get("arr", "")),
            }
        )
    return cleaned


# --------------------------------------------------------------------------- exercise 5 ----
def dedupe_by_key(
    rows: Iterable[Mapping[str, Any]],
    key: Callable[[Mapping[str, Any]], Hashable | None],
    *,
    prefer: Callable[[Mapping[str, Any]], Any] | None = None,
    fill_missing: bool = False,
) -> list[dict[str, Any]]:
    """Collapse rows that share a key into one survivor, keeping first-seen order."""
    order: list[Any] = []  # one entry per output row, in order of first appearance
    groups: dict[Any, list[Mapping[str, Any]]] = {}
    for row in rows:
        k = key(row)
        slot = k if k is not None else object()  # key-less rows never match anything
        if slot not in groups:
            groups[slot] = []
            order.append(slot)
        groups[slot].append(row)

    result: list[dict[str, Any]] = []
    for slot in order:
        group = groups[slot]
        # sorted() is stable, also with reverse=True, so ties keep their original order.
        ranked = sorted(group, key=prefer, reverse=True) if prefer is not None else group
        winner = dict(ranked[0])  # a copy: never mutate the caller's rows
        if fill_missing:
            for other in ranked[1:]:
                for field_name, value in other.items():
                    if winner.get(field_name) in (None, "") and value not in (None, ""):
                        winner[field_name] = value
        result.append(winner)
    return result


# --------------------------------------------------------------------------- exercise 6 ----
def validate_rows(
    rows: Iterable[Mapping[str, Any]],
) -> tuple[list[CustomerRecord], list[RejectedRow]]:
    """Split rows into (valid records, rejected rows with reasons). Never raises on bad data."""
    good: list[CustomerRecord] = []
    rejected: list[RejectedRow] = []
    for index, row in enumerate(rows):
        try:
            good.append(CustomerRecord.model_validate(row))
        except ValidationError as exc:
            errors = [
                f"{'.'.join(str(part) for part in e['loc'])}: {e['msg']}" for e in exc.errors()
            ]
            rejected.append(RejectedRow(index=index, row=dict(row), errors=errors))
    return good, rejected


# --------------------------------------------------------------------------- exercise 7 ----
# `WHERE ... IS NOT ...` makes an unchanged row a true no-op, so rowcount tells us what changed.
_UPSERT = """
INSERT INTO customers (customer_id, name, email, phone, signup_date, plan, arr_cents)
VALUES (:customer_id, :name, :email, :phone, :signup_date, :plan, :arr_cents)
ON CONFLICT (customer_id) DO UPDATE SET
    name = excluded.name,
    email = excluded.email,
    phone = excluded.phone,
    signup_date = excluded.signup_date,
    plan = excluded.plan,
    arr_cents = excluded.arr_cents
WHERE customers.name IS NOT excluded.name
   OR customers.email IS NOT excluded.email
   OR customers.phone IS NOT excluded.phone
   OR customers.signup_date IS NOT excluded.signup_date
   OR customers.plan IS NOT excluded.plan
   OR customers.arr_cents IS NOT excluded.arr_cents
"""


def load_idempotent(conn: sqlite3.Connection, rows: Iterable[Mapping[str, Any]]) -> int:
    """Upsert customers; running it twice with the same rows changes nothing the second time."""
    changed = 0
    with conn:  # one transaction: commit if the loop finishes, roll EVERYTHING back on an error
        for row in rows:
            changed += conn.execute(_UPSERT, row).rowcount
    return changed


# --------------------------------------------------------------------------- exercise 8 ----
def find_customer_by_email(conn: sqlite3.Connection, email: str) -> tuple[str, str, str] | None:
    """One customer as ``(customer_id, name, email)`` or ``None`` -- parameterised, NOCASE."""
    return conn.execute(
        "SELECT customer_id, name, email FROM customers WHERE email = ? COLLATE NOCASE", (email,)
    ).fetchone()


def top_customers(conn: sqlite3.Connection, limit: int = 3) -> list[tuple[str, str, int]]:
    """The biggest customers by PAID revenue: ``(customer_id, name, total_cents)``."""
    return conn.execute(
        """
        SELECT c.customer_id, c.name, SUM(o.amount_cents) AS total_cents
        FROM customers AS c
        JOIN orders AS o ON o.customer_id = c.customer_id
        WHERE o.status = 'paid'
        GROUP BY c.customer_id, c.name
        ORDER BY total_cents DESC, c.customer_id
        LIMIT ?
        """,
        (limit,),
    ).fetchall()


def customers_without_orders(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    """Customers who never ordered anything: ``(customer_id, name)``, by customer_id."""
    return conn.execute(
        """
        SELECT c.customer_id, c.name
        FROM customers AS c
        LEFT JOIN orders AS o ON o.customer_id = c.customer_id
        WHERE o.order_id IS NULL
        ORDER BY c.customer_id
        """
    ).fetchall()


def revenue_by_month(conn: sqlite3.Connection) -> list[tuple[str, int]]:
    """PAID revenue per calendar month: ``("2024-01", cents)``, oldest month first."""
    return conn.execute(
        """
        SELECT strftime('%Y-%m', order_date) AS month, SUM(amount_cents)
        FROM orders
        WHERE status = 'paid'
        GROUP BY month
        ORDER BY month
        """
    ).fetchall()


def latest_order_per_customer(conn: sqlite3.Connection) -> list[tuple[str, str, str]]:
    """Each customer's most recent order (any status): ``(customer_id, order_id, order_date)``."""
    return conn.execute(
        """
        SELECT customer_id, order_id, order_date
        FROM (
            SELECT customer_id, order_id, order_date,
                   ROW_NUMBER() OVER (
                       PARTITION BY customer_id ORDER BY order_date DESC, order_id DESC
                   ) AS rn
            FROM orders
        )
        WHERE rn = 1
        ORDER BY customer_id
        """
    ).fetchall()


def running_revenue(conn: sqlite3.Connection, customer_id: str) -> list[tuple[str, int, int]]:
    """One customer's PAID orders with a running total: ``(order_id, amount_cents, running)``."""
    return conn.execute(
        """
        SELECT order_id, amount_cents,
               SUM(amount_cents) OVER (
                   ORDER BY order_date, order_id
                   ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
               ) AS running_cents
        FROM orders
        WHERE customer_id = ? AND status = 'paid'
        ORDER BY order_date, order_id
        """,
        (customer_id,),
    ).fetchall()
