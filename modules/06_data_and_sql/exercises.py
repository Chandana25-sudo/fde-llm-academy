"""Module 06 -- YOUR exercises. Implement each function, then run:

    uv run academy test 6        # stops at the first failure, with a readable message

Work top to bottom: later exercises reuse earlier ones (clean_rows uses 1-3, validate_rows
checks what clean_rows produced, load_idempotent stores what validate_rows accepted).

Everything ABOVE the first exercise is GIVEN: ``clean_text``, ``is_missing``, the alias tables,
the Pydantic model ``CustomerRecord``, the SQL ``SCHEMA`` and ``connect()``. Read it -- it is
the vocabulary the exercises are written in -- but you do not have to write it.

Habit to build: every cleaner is a PURE function (value in, value out, no globals, no clock).
Every database function takes the ``conn`` as its FIRST argument and never opens one itself,
so the tests hand in a fresh in-memory database.
"""

from __future__ import annotations

import re
import sqlite3
import unicodedata
from collections.abc import Callable, Hashable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date, datetime  # noqa: F401  (datetime: exercise 3)
from decimal import ROUND_HALF_EVEN, Decimal  # noqa: F401  (exercise 2)
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError, field_validator  # noqa: F401  (ValidationError: exercise 6)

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
def normalize_phone(raw: object) -> str | None:
    """Turn any North-American-looking phone number into E.164 (``+14155550123``), or ``None``.

    Rules (applied in this order):
      1. blank / missing (see ``is_missing``)                      -> None
      2. drop a trailing extension: "ext. 22", "extension 7", "x9" -> not part of the number
      3. text that starts with "+" is international: keep the digits as ``+<digits>`` when there
         are 8 to 15 of them, otherwise None.  ("+44 20 7946 0105" -> "+442079460105")
      4. 10 digits                                                  -> "+1" + digits
      5. 11 digits starting with 1                                  -> "+" + digits
      6. anything else (7 digits, words, too long)                  -> None. Never guess.

    ``(415) 555-0101``, ``415.555.0101``, ``1-415-555-0101`` and ``+1 415 555 0101 ext. 22`` must
    all give ``+14155550101``.

    Hint: ``re.sub(r"\\D", "", text)`` keeps only the digits. Start from ``clean_text(raw)``.
    """
    raise NotImplementedError("exercise 1: normalize_phone")


# --------------------------------------------------------------------------- exercise 2 ----
def parse_money(raw: object) -> int | None:
    """Parse a messy money cell into INTEGER CENTS. Money is never a float.

        "$1,234.56" -> 123456      "USD 99"     -> 9900     "1234.5"   -> 123450
        "€1.234,56" -> 123456      "12,50"      -> 1250     "1 234,56" -> 123456
        "(45.00)"   -> -4500       "-$12.50"    -> -1250    "$0.99"    -> 99

    * ``None``, blank and "n/a"-style cells (``is_missing``) -> ``None``.
    * An ``int`` / ``float`` is a number of DOLLARS: ``19.99`` -> 1999, ``5`` -> 500.
      (Go through ``Decimal(str(x))``: ``19.99 * 100`` is ``1998.9999999999998`` in floating point.)
    * Negative if it is wrapped in parentheses or has a ``-`` before the digits (or at the end).
    * Which character is the decimal point? Look at the LAST ``.`` or ``,``: exactly 3 digits
      after it means it groups thousands ("1,234" -> 123400, "1.234.567" -> 123456700); 1 or 2
      digits means it is the decimal point ("12,5" -> 1250); more than 3 -> ``ValueError``.
    * ``$ € £`` and the codes ``USD EUR GBP`` are ignored. Any OTHER letter (``"12 apples"``,
      ``"1e5"``) or a cell with no digit at all (``"free"``) -> ``ValueError``.

    Hint: build the answer from integers (``int(whole) * 100 + int(fraction)``) -- no float needed.
    """
    raise NotImplementedError("exercise 2: parse_money")


# --------------------------------------------------------------------------- exercise 3 ----
def normalize_date(raw: object) -> str | None:
    """Return an ISO-8601 date string ``YYYY-MM-DD``.

    * blank / missing -> ``None``.
    * ISO input (``2024-01-08``, ``2024-01-08T09:30:00Z``, ``20240108``) -> just the date part.
      ``datetime.fromisoformat`` (Python 3.11+) understands all three.
    * Slashes are US order, MONTH first: ``03/05/2023`` is March 5th. A 2-digit year is allowed
      (``3/5/23``). Dots are European, DAY first: ``05.03.2023`` is also March 5th.
    * Month names: ``5 Mar 2023``, ``5 March 2023``, ``Mar 5, 2023``, ``March 5 2023``.
    * Anything else, or a date that does not exist (``06/31/2023``, ``13/45/2024``) ->
      ``ValueError``. A loud error beats a silently wrong date.

    Hint: try ``datetime.strptime(text, fmt)`` for each format in a tuple; the first one that
    does not raise ``ValueError`` wins.
    """
    raise NotImplementedError("exercise 3: normalize_date")


# --------------------------------------------------------------------------- exercise 4 ----
def clean_rows(rows: Iterable[Mapping[Any, Any]]) -> list[dict[str, Any]]:
    """Turn raw customer rows (e.g. from ``csv.DictReader``) into canonical dicts.

    Every output dict has EXACTLY these keys, in this order, for every input row (same count,
    same order -- cleaning never drops a row; judging rows is ``validate_rows``' job):

        customer_id  stripped and UPPER-cased ("c-1002" -> "C-1002"); blank -> None
        name         ``clean_text``; blank -> None   (do NOT title-case names: "O'Neil", "van der Berg")
        email        ``clean_text`` then lower-cased; blank -> None
        phone        ``normalize_phone``                         (None if it does not parse)
        signup_date  ``normalize_date``                          (None if blank OR unparseable)
        plan         lower-cased, then mapped through ``PLAN_ALIASES`` when it is a known spelling;
                     an unknown spelling ("gold") is kept lower-cased; blank -> None
        arr_cents    ``parse_money`` of the ``arr`` column       (None if blank OR unparseable)

    Header names are messy too: normalise each key with ``clean_text``, lower-case it, turn every
    run of non-alphanumeric characters into ``_`` and strip leading/trailing ``_``
    ("E-mail" -> "e_mail", "Signup Date" -> "signup_date"), then map it through ``HEADER_ALIASES``
    ("e_mail" -> "email"). Unknown columns are ignored, a missing column counts as blank, and
    ``csv.DictReader`` may hand you the key ``None`` for overflow cells -- skip non-string keys.

    ``ValueError`` from a parser must NOT escape: store ``None`` instead. The input rows must not
    be modified.
    """
    raise NotImplementedError("exercise 4: clean_rows")


# --------------------------------------------------------------------------- exercise 5 ----
def dedupe_by_key(
    rows: Iterable[Mapping[str, Any]],
    key: Callable[[Mapping[str, Any]], Hashable | None],
    *,
    prefer: Callable[[Mapping[str, Any]], Any] | None = None,
    fill_missing: bool = False,
) -> list[dict[str, Any]]:
    """Collapse rows that share a key into ONE survivor.

    * ``key(row)`` says what makes two rows "the same thing" (e.g. ``lambda r: r["email"]``).
    * The output has one dict per distinct key, ordered by FIRST APPEARANCE of that key.
    * Which duplicate survives? With ``prefer`` the row with the HIGHEST ``prefer(row)`` wins;
      ties go to the earlier row. Without ``prefer`` the first row wins.
    * ``fill_missing=True`` (survivorship): any field of the winner that is ``None`` or ``""`` is
      filled from the other duplicates, best-ranked first.
    * Rows whose key is ``None`` are never merged with anything: they all stay, in place.
    * Return NEW dicts; never mutate the rows you were given.

    Hint: group rows in a ``dict[key, list[row]]`` plus a list that remembers the order;
    ``sorted(group, key=prefer, reverse=True)`` is stable, so ties keep their original order.
    """
    raise NotImplementedError("exercise 5: dedupe_by_key")


# --------------------------------------------------------------------------- exercise 6 ----
def validate_rows(
    rows: Iterable[Mapping[str, Any]],
) -> tuple[list[CustomerRecord], list[RejectedRow]]:
    """Split rows into ``(valid records, rejected rows)``. Never raises on bad DATA.

    * Validate each row with ``CustomerRecord.model_validate(row)`` (the Pydantic model above).
    * Good rows become ``CustomerRecord`` objects, in input order.
    * A bad row becomes ``RejectedRow(index, row, errors)``: ``index`` is its 0-based position in
      ``rows``; ``errors`` has ONE string per problem, formatted ``"<field>: <message>"``
      (``"email: Value error, not an email address"``). A row with two problems gets two strings.
      A reject is a deliverable -- the customer needs to see why a row was refused.

    Hint: catch ``pydantic.ValidationError``; ``exc.errors()`` is a list of dicts with ``loc``
    (a tuple of field names) and ``msg``.
    """
    raise NotImplementedError("exercise 6: validate_rows")


# --------------------------------------------------------------------------- exercise 7 ----
def load_idempotent(conn: sqlite3.Connection, rows: Iterable[Mapping[str, Any]]) -> int:
    """Upsert customer rows into ``customers`` and return how many rows were NEW OR CHANGED.

    Each row is a dict with all seven keys of ``CustomerRecord`` (``record.model_dump()``).

    * Same ``customer_id`` already stored -> update it; otherwise insert it. Use
      ``INSERT ... ON CONFLICT (customer_id) DO UPDATE SET ...`` (SQLite 3.24+), with
      named parameters (``:customer_id``), never string formatting.
    * Idempotent: loading the same rows twice leaves the same table AND the second call
      returns 0. Do that by adding a ``WHERE`` to the ``DO UPDATE`` so a row that did not
      really change is skipped (compare with ``IS NOT``, which treats NULLs sanely), then add
      up ``cursor.rowcount`` (1 for an insert or a real update, 0 for a skipped no-op).
    * All or nothing: if ANY row fails (a CHECK or UNIQUE constraint raises
      ``sqlite3.IntegrityError``), nothing from this call may remain in the table.
      ``with conn:`` commits on success and rolls back on an exception.
    * ``rows`` may be a one-shot generator: read it once.
    """
    raise NotImplementedError("exercise 7: load_idempotent")


# --------------------------------------------------------------------------- exercise 8 ----
# Six small queries. Return what ``cursor.fetchall()`` / ``fetchone()`` gives you (tuples).
# User-supplied values go in through ``?`` placeholders -- NEVER an f-string.
def find_customer_by_email(conn: sqlite3.Connection, email: str) -> tuple[str, str, str] | None:
    """One customer as ``(customer_id, name, email)`` or ``None``.

    Match case-insensitively (``... WHERE email = ? COLLATE NOCASE``). The tests try an email
    that contains an apostrophe and one that is an injection attempt (``' OR '1'='1``); a
    parameterised query shrugs both off, string formatting does not.
    """
    raise NotImplementedError("exercise 8: find_customer_by_email")


def top_customers(conn: sqlite3.Connection, limit: int = 3) -> list[tuple[str, str, int]]:
    """The biggest customers by PAID revenue: ``(customer_id, name, total_cents)`` tuples.

    JOIN customers to orders, keep ``status = 'paid'`` only, GROUP BY customer, SUM the cents.
    Highest total first; ties by ``customer_id`` ascending; at most ``limit`` rows (bind the
    limit with ``?``). Customers with no paid orders do not appear.
    """
    raise NotImplementedError("exercise 8: top_customers")


def customers_without_orders(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    """Customers with NO orders at all (any status): ``(customer_id, name)`` by customer_id.

    Hint: ``LEFT JOIN orders ... WHERE orders.order_id IS NULL`` -- the classic anti-join.
    """
    raise NotImplementedError("exercise 8: customers_without_orders")


def revenue_by_month(conn: sqlite3.Connection) -> list[tuple[str, int]]:
    """PAID revenue per calendar month: ``("2024-01", total_cents)`` tuples, oldest first.

    Hint: ``strftime('%Y-%m', order_date)`` and GROUP BY it. Dates are stored as ISO text.
    """
    raise NotImplementedError("exercise 8: revenue_by_month")


def latest_order_per_customer(conn: sqlite3.Connection) -> list[tuple[str, str, str]]:
    """Each customer's most recent order, any status: ``(customer_id, order_id, order_date)``.

    Order the rows by ``customer_id``. "Most recent" = latest ``order_date``; if two orders
    share a date, the larger ``order_id`` wins.

    Hint: a WINDOW function. ``ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date
    DESC, order_id DESC)`` in a subquery, then keep ``rn = 1``.
    """
    raise NotImplementedError("exercise 8: latest_order_per_customer")


def running_revenue(conn: sqlite3.Connection, customer_id: str) -> list[tuple[str, int, int]]:
    """One customer's PAID orders with a running total: ``(order_id, amount_cents, running)``.

    Oldest first (``ORDER BY order_date, order_id``). ``running`` is the sum of ``amount_cents``
    of this order and every earlier one. Bind ``customer_id`` with ``?``.

    Hint: ``SUM(amount_cents) OVER (ORDER BY order_date, order_id ROWS BETWEEN UNBOUNDED
    PRECEDING AND CURRENT ROW)``.
    """
    raise NotImplementedError("exercise 8: running_revenue")
