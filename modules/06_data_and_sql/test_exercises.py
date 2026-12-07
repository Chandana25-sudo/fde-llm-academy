"""Tests for module 06. Run:  uv run academy test 6

No network, no files, no clock: every test builds its own inline data, and every database test
gets a brand-new in-memory SQLite database. Read a failing assertion's message -- they are
written to tell you what to look at.
"""

from __future__ import annotations

import sqlite3

import pytest


# ---------------------------------------------------------------------------- fixtures ----
@pytest.fixture
def db(ex):
    """A fresh in-memory database with the schema, four customers and six orders."""
    conn = ex.connect()
    customers = [
        (
            "C-1001",
            "Dana O'Neil",
            "dana.o'neil@example.com",
            "+14155550101",
            "2023-03-05",
            "pro",
            1200000,
        ),
        ("C-1002", "Marcus Webb", "marcus.webb@example.com", None, "2023-03-17", "pro", 840000),
        ("C-1003", "Aiko Tanaka", "aiko.tanaka@example.test", None, "2023-03-09", "enterprise", 0),
        ("C-1004", "Sofia Marin", "sofia.marin@example.com", None, "2023-04-01", "free", 0),
    ]
    with conn:
        conn.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?, ?, ?)", customers)
    ex.seed_orders(
        conn,
        [
            ("O-1", "C-1001", "2024-01-15", 5000, "paid"),
            ("O-2", "C-1001", "2024-02-10", 7500, "paid"),
            ("O-3", "C-1002", "2024-01-20", 2000, "paid"),
            ("O-4", "C-1002", "2024-02-02", 9900, "refunded"),
            ("O-5", "C-1004", "2024-02-14", 12000, "paid"),
            ("O-6", "C-1001", "2024-02-20", 1000, "pending"),
        ],
    )
    return conn


def customer_row(**overrides):
    """A complete, valid customer dict (the shape load_idempotent receives)."""
    row = {
        "customer_id": "C-2001",
        "name": "Test Person",
        "email": "test.person@example.com",
        "phone": "+14155550199",
        "signup_date": "2024-01-02",
        "plan": "pro",
        "arr_cents": 100000,
    }
    row.update(overrides)
    return row


# ---------------------------------------------------------------------------- exercise 1 ----
@pytest.mark.parametrize(
    "raw",
    [
        "(415) 555-0101",
        "415.555.0101",
        "415 555 0101",
        "4155550101",
        "1-415-555-0101",
        "+1 (415) 555-0101",
        "+1 415 555 0101 ext. 22",
        "415-555-0101 x9",
        "  (415)\u00a0555-0101  ",  # non-breaking space
        "415-555-0101 Extension 7",
    ],
)
def test_normalize_phone_us_formats_all_collapse_to_one_value(ex, raw):
    assert ex.normalize_phone(raw) == "+14155550101"


def test_normalize_phone_international_numbers_keep_their_country_code(ex):
    assert ex.normalize_phone("+44 20 7946 0105") == "+442079460105"
    assert ex.normalize_phone("+44 (0) 20 7946 0105") == "+4402079460105", "keep what is written"


@pytest.mark.parametrize(
    "raw",
    [
        None,
        "",
        "   ",
        "n/a",
        "N/A",
        "-",
        "call after 5pm",
        "555-0108",
        "+12",
        "415-555-01011234567",
    ],
)
def test_normalize_phone_returns_none_instead_of_guessing(ex, raw):
    assert ex.normalize_phone(raw) is None


# ---------------------------------------------------------------------------- exercise 2 ----
@pytest.mark.parametrize(
    ("raw", "cents"),
    [
        ("$1,234.56", 123456),
        ("1234.5", 123450),
        ("1234", 123400),
        ("USD 99", 9900),
        ("$0.99", 99),
        ("€1.234,56", 123456),
        ("1.800,00 €", 180000),
        ("1 234,56", 123456),
        ("12,50", 1250),
        ("12,5", 1250),
        ("1,234", 123400),
        ("1.234.567", 123456700),
        ("(45.00)", -4500),
        ("-$12.50", -1250),
        ("$-12.50", -1250),
        ("0", 0),
        ("  $ 12,000.00 ", 1200000),
    ],
)
def test_parse_money_strings(ex, raw, cents):
    result = ex.parse_money(raw)
    assert result == cents, f"parse_money({raw!r}) gave {result!r}, expected {cents}"


def test_parse_money_numbers_are_dollars_and_exact(ex):
    assert ex.parse_money(19.99) == 1999, (
        "19.99 * 100 is 1998.9999999999998 as a float: use Decimal"
    )
    assert ex.parse_money(5) == 500
    assert ex.parse_money(0.1 + 0.2) == 30
    assert isinstance(ex.parse_money(19.99), int)


@pytest.mark.parametrize("raw", [None, "", "  ", "n/a", "-", "null"])
def test_parse_money_missing_is_none(ex, raw):
    assert ex.parse_money(raw) is None


@pytest.mark.parametrize("raw", ["free", "12 apples", "1e5", "$", "1,2345"])
def test_parse_money_garbage_raises_value_error(ex, raw):
    with pytest.raises(ValueError):
        ex.parse_money(raw)


# ---------------------------------------------------------------------------- exercise 3 ----
@pytest.mark.parametrize(
    ("raw", "iso"),
    [
        ("2023-03-05", "2023-03-05"),
        ("2024-01-08T09:30:00Z", "2024-01-08"),
        ("2024-01-08 09:30:00", "2024-01-08"),
        ("20240108", "2024-01-08"),
        ("03/05/2023", "2023-03-05"),
        ("3/5/23", "2023-03-05"),
        ("05.03.2023", "2023-03-05"),
        ("2023/03/05", "2023-03-05"),
        ("5 Mar 2023", "2023-03-05"),
        ("5 March 2023", "2023-03-05"),
        ("Mar 5, 2023", "2023-03-05"),
        ("March 5, 2023", "2023-03-05"),
        ("  Mar  5,  2023 ", "2023-03-05"),
        ("12/31/2023", "2023-12-31"),
    ],
)
def test_normalize_date_formats(ex, raw, iso):
    assert ex.normalize_date(raw) == iso


def test_normalize_date_slashes_are_month_first_dots_are_day_first(ex):
    assert ex.normalize_date("04/03/2024") == "2024-04-03", "slashes: MONTH first (US)"
    assert ex.normalize_date("04.03.2024") == "2024-03-04", "dots: DAY first (European)"


@pytest.mark.parametrize("raw", [None, "", "n/a", "  "])
def test_normalize_date_missing_is_none(ex, raw):
    assert ex.normalize_date(raw) is None


@pytest.mark.parametrize(
    "raw", ["06/31/2023", "13/45/2024", "someday", "2023-02-30", "13/05/2023", "2023"]
)
def test_normalize_date_impossible_dates_raise(ex, raw):
    with pytest.raises(ValueError):
        ex.normalize_date(raw)


# ---------------------------------------------------------------------------- exercise 4 ----
RAW = {
    "Customer ID": " c-1002 ",
    "Full Name": "  Marcus\u00a0 Webb ",
    "E-mail": " Marcus.Webb@Example.COM ",
    "Phone": "415.555.0102",
    "Signup Date": "03/17/2023",
    "Plan": "Professional",
    "ARR": "$8,400",
}
CLEAN = {
    "customer_id": "C-1002",
    "name": "Marcus Webb",
    "email": "marcus.webb@example.com",
    "phone": "+14155550102",
    "signup_date": "2023-03-17",
    "plan": "pro",
    "arr_cents": 840000,
}


def test_clean_rows_normalises_every_field(ex):
    assert ex.clean_rows([RAW]) == [CLEAN]


def test_clean_rows_key_order_is_fixed(ex):
    (row,) = ex.clean_rows([RAW])
    assert list(row) == [
        "customer_id",
        "name",
        "email",
        "phone",
        "signup_date",
        "plan",
        "arr_cents",
    ]


def test_clean_rows_understands_header_aliases(ex):
    raw = {
        "ID": "c-7",
        "customer_name": "Zoë Lindqvist",
        "Email Address": "ZOE@example.org",
        "Mobile": "(415) 555-0107",
        "created_at": "2024-01-08T09:30:00Z",
        "TIER": "ent",
        "Annual Revenue": "USD 45000",
    }
    (row,) = ex.clean_rows([raw])
    assert row == {
        "customer_id": "C-7",
        "name": "Zoë Lindqvist",
        "email": "zoe@example.org",
        "phone": "+14155550107",
        "signup_date": "2024-01-08",
        "plan": "enterprise",
        "arr_cents": 4500000,
    }


def test_clean_rows_never_raises_on_bad_cells_it_stores_none(ex):
    raw = {**RAW, "Signup Date": "06/31/2023", "ARR": "free", "Phone": "call after 5pm"}
    (row,) = ex.clean_rows([raw])
    assert row["signup_date"] is None
    assert row["arr_cents"] is None
    assert row["phone"] is None
    assert row["name"] == "Marcus Webb"


def test_clean_rows_blank_and_missing_columns_become_none(ex):
    (row,) = ex.clean_rows([{"Customer ID": "C-1013", "Name": "  ", "E-mail": None}])
    assert row == {
        "customer_id": "C-1013",
        "name": None,
        "email": None,
        "phone": None,
        "signup_date": None,
        "plan": None,
        "arr_cents": None,
    }


def test_clean_rows_unknown_plan_is_kept_for_validation_to_reject(ex):
    (row,) = ex.clean_rows([{**RAW, "Plan": " Gold "}])
    assert row["plan"] == "gold", (
        "do not guess a plan: keep it (lower-cased) so validation can refuse it"
    )


def test_clean_rows_ignores_csv_overflow_cells_and_unknown_columns(ex):
    raw = {**RAW, None: ["spill", "over"], "Favourite colour": "teal"}
    assert ex.clean_rows([raw]) == [CLEAN]


def test_clean_rows_keeps_every_row_in_order_and_does_not_mutate_input(ex):
    rows = [dict(RAW), {"Customer ID": "c-9"}, dict(RAW, **{"Customer ID": "c-3"})]
    snapshot = [dict(r) for r in rows]
    out = ex.clean_rows(rows)
    assert [r["customer_id"] for r in out] == ["C-1002", "C-9", "C-3"]
    assert rows == snapshot, "clean_rows must not modify its input"


def test_clean_rows_does_not_title_case_names(ex):
    (row,) = ex.clean_rows([{"Customer ID": "c-1", "Name": "  dana   o'neil "}])
    assert row["name"] == "dana o'neil"


# ---------------------------------------------------------------------------- exercise 5 ----
def test_dedupe_first_row_wins_by_default(ex):
    rows = [{"k": "a", "v": 1}, {"k": "b", "v": 2}, {"k": "a", "v": 3}]
    assert ex.dedupe_by_key(rows, lambda r: r["k"]) == [{"k": "a", "v": 1}, {"k": "b", "v": 2}]


def test_dedupe_prefer_picks_the_highest_but_keeps_first_seen_position(ex):
    rows = [{"k": "a", "v": 1}, {"k": "b", "v": 2}, {"k": "a", "v": 9}]
    out = ex.dedupe_by_key(rows, lambda r: r["k"], prefer=lambda r: r["v"])
    assert out == [{"k": "a", "v": 9}, {"k": "b", "v": 2}], "key a keeps slot 0, but the v=9 row"


def test_dedupe_prefer_ties_go_to_the_earlier_row(ex):
    rows = [{"k": "a", "id": 1, "v": 5}, {"k": "a", "id": 2, "v": 5}]
    out = ex.dedupe_by_key(rows, lambda r: r["k"], prefer=lambda r: r["v"])
    assert out == [{"k": "a", "id": 1, "v": 5}]


def test_dedupe_fill_missing_borrows_blanks_from_the_losers(ex):
    rows = [
        {"email": "a@x.test", "phone": None, "name": "A", "arr": 0},
        {"email": "a@x.test", "phone": "+14155550101", "name": "", "arr": 5},
        {"email": "a@x.test", "phone": "+14155550102", "name": "Alice", "arr": 7},
    ]
    out = ex.dedupe_by_key(rows, lambda r: r["email"], prefer=lambda r: r["arr"], fill_missing=True)
    assert out == [{"email": "a@x.test", "phone": "+14155550102", "name": "Alice", "arr": 7}]
    out = ex.dedupe_by_key(rows, lambda r: r["email"], fill_missing=True)
    # first row wins; its None phone is filled from the best-ranked duplicate (the 2nd row, since no prefer)
    assert out == [{"email": "a@x.test", "phone": "+14155550101", "name": "A", "arr": 0}]


def test_dedupe_without_fill_missing_leaves_blanks_alone(ex):
    rows = [{"k": 1, "phone": None}, {"k": 1, "phone": "+14155550101"}]
    assert ex.dedupe_by_key(rows, lambda r: r["k"]) == [{"k": 1, "phone": None}]


def test_dedupe_rows_without_a_key_are_never_merged(ex):
    rows = [{"email": None, "n": 1}, {"email": None, "n": 2}, {"email": "a@x.test", "n": 3}]
    assert ex.dedupe_by_key(rows, lambda r: r["email"]) == rows


def test_dedupe_returns_copies_and_does_not_mutate(ex):
    rows = [{"k": 1, "phone": None}, {"k": 1, "phone": "+14155550101"}]
    snapshot = [dict(r) for r in rows]
    out = ex.dedupe_by_key(rows, lambda r: r["k"], fill_missing=True)
    assert rows == snapshot, "the input rows must be left untouched"
    out[0]["phone"] = "changed"
    assert rows[0]["phone"] is None, "return NEW dicts, not the caller's"


def test_dedupe_accepts_a_generator_and_empty_input(ex):
    assert ex.dedupe_by_key(iter([]), lambda r: r["k"]) == []
    out = ex.dedupe_by_key(({"k": i % 2} for i in range(5)), lambda r: r["k"])
    assert out == [{"k": 0}, {"k": 1}]


# ---------------------------------------------------------------------------- exercise 6 ----
def test_validate_rows_accepts_good_rows_as_records(ex):
    good, rejected = ex.validate_rows([customer_row(), customer_row(customer_id="C-2002")])
    assert rejected == []
    assert [type(r).__name__ for r in good] == ["CustomerRecord", "CustomerRecord"]
    assert [r.customer_id for r in good] == ["C-2001", "C-2002"]
    assert good[0].model_dump() == customer_row()


def test_validate_rows_splits_good_from_bad_and_keeps_the_original_index(ex):
    rows = [customer_row(), customer_row(plan="gold"), customer_row(customer_id="C-2003")]
    good, rejected = ex.validate_rows(rows)
    assert [r.customer_id for r in good] == ["C-2001", "C-2003"]
    assert len(rejected) == 1
    assert rejected[0].index == 1, "index is the 0-based position in the INPUT list"
    assert rejected[0].row["plan"] == "gold", (
        "keep the offending row so it can be shown to the customer"
    )


def test_validate_rows_reports_every_problem_as_field_colon_message(ex):
    bad = customer_row(email="not-an-email", plan="gold", signup_date="2023-02-30")
    _, rejected = ex.validate_rows([bad])
    errors = rejected[0].errors
    assert len(errors) == 3, f"one string per problem, got {errors}"
    fields = sorted(e.split(":")[0] for e in errors)
    assert fields == ["email", "plan", "signup_date"]
    assert all(": " in e for e in errors)


def test_validate_rows_rejects_missing_required_values(ex):
    rows = [
        customer_row(email=None),
        customer_row(name=None),
        customer_row(signup_date=None),
        customer_row(customer_id=None),
    ]
    good, rejected = ex.validate_rows(rows)
    assert good == []
    assert [r.index for r in rejected] == [0, 1, 2, 3]
    assert rejected[0].errors[0].startswith("email:")


def test_validate_rows_optional_and_defaulted_fields(ex):
    row = customer_row(phone=None, arr_cents=None)
    good, rejected = ex.validate_rows([row])
    assert rejected == []
    assert good[0].phone is None
    assert good[0].arr_cents == 0, "a blank ARR is stored as 0"


def test_validate_rows_rejects_negative_money_and_bad_phone(ex):
    _, rejected = ex.validate_rows([customer_row(arr_cents=-5), customer_row(phone="415-555-0101")])
    assert rejected[0].errors[0].startswith("arr_cents:")
    assert rejected[1].errors[0].startswith("phone:")


def test_validate_rows_accepts_a_generator(ex):
    good, _ = ex.validate_rows(customer_row(customer_id=f"C-{n}") for n in range(2000, 2003))
    assert len(good) == 3


# ---------------------------------------------------------------------------- exercise 7 ----
def count(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]


def test_load_inserts_new_rows_and_reports_them(ex):
    conn = ex.connect()
    rows = [customer_row(), customer_row(customer_id="C-2002", email="b@example.com")]
    assert ex.load_idempotent(conn, rows) == 2
    stored = conn.execute(
        "SELECT customer_id, name, plan, arr_cents FROM customers ORDER BY 1"
    ).fetchall()
    assert stored == [
        ("C-2001", "Test Person", "pro", 100000),
        ("C-2002", "Test Person", "pro", 100000),
    ]


def test_load_twice_is_a_no_op_the_second_time(ex):
    conn = ex.connect()
    rows = [customer_row(), customer_row(customer_id="C-2002", email="b@example.com", phone=None)]
    ex.load_idempotent(conn, rows)
    before = conn.execute("SELECT * FROM customers ORDER BY 1").fetchall()
    assert ex.load_idempotent(conn, rows) == 0, "nothing changed, so nothing should be reported"
    assert conn.execute("SELECT * FROM customers ORDER BY 1").fetchall() == before
    assert count(conn) == 2, "re-running must not create duplicates"


def test_load_updates_a_changed_row_in_place(ex):
    conn = ex.connect()
    ex.load_idempotent(
        conn, [customer_row(), customer_row(customer_id="C-2002", email="b@example.com")]
    )
    changed = ex.load_idempotent(
        conn,
        [
            customer_row(plan="enterprise", arr_cents=900000),
            customer_row(customer_id="C-2002", email="b@example.com"),
        ],
    )
    assert changed == 1, "only the row that really changed counts"
    row = conn.execute(
        "SELECT plan, arr_cents FROM customers WHERE customer_id = 'C-2001'"
    ).fetchone()
    assert row == ("enterprise", 900000)
    assert count(conn) == 2


def test_load_treats_null_to_value_and_value_to_null_as_changes(ex):
    conn = ex.connect()
    ex.load_idempotent(conn, [customer_row(phone=None)])
    assert ex.load_idempotent(conn, [customer_row(phone="+14155550199")]) == 1, (
        "NULL -> value is a change"
    )
    assert ex.load_idempotent(conn, [customer_row(phone=None)]) == 1, "value -> NULL is a change"
    assert ex.load_idempotent(conn, [customer_row(phone=None)]) == 0


def test_load_is_all_or_nothing(ex):
    conn = ex.connect()
    rows = [customer_row(), customer_row(customer_id="C-2002", email="b@example.com", plan="gold")]
    with pytest.raises(sqlite3.IntegrityError):
        ex.load_idempotent(conn, rows)
    assert count(conn) == 0, "the first row must be rolled back when the second one fails"


def test_load_accepts_a_one_shot_generator_and_empty_input(ex):
    conn = ex.connect()
    assert ex.load_idempotent(conn, iter([])) == 0
    gen = (customer_row(customer_id=f"C-{n}", email=f"p{n}@example.com") for n in range(3000, 3004))
    assert ex.load_idempotent(conn, gen) == 4
    assert count(conn) == 4


def test_load_survives_values_that_look_like_sql(ex):
    conn = ex.connect()
    tricky = customer_row(name="Robert'); DROP TABLE customers;--")
    assert ex.load_idempotent(conn, [tricky]) == 1
    assert (
        conn.execute("SELECT name FROM customers").fetchone()[0]
        == "Robert'); DROP TABLE customers;--"
    )


# ---------------------------------------------------------------------------- exercise 8 ----
def test_find_customer_by_email_is_case_insensitive(ex, db):
    assert ex.find_customer_by_email(db, "MARCUS.WEBB@example.com") == (
        "C-1002",
        "Marcus Webb",
        "marcus.webb@example.com",
    )
    assert ex.find_customer_by_email(db, "nobody@example.com") is None


def test_find_customer_by_email_handles_an_apostrophe(ex, db):
    row = ex.find_customer_by_email(db, "dana.o'neil@example.com")
    assert row is not None and row[0] == "C-1001", "an apostrophe must be data, not SQL syntax"


def test_find_customer_by_email_is_not_injectable(ex, db):
    assert ex.find_customer_by_email(db, "' OR '1'='1") is None, (
        "use a ? placeholder, never an f-string"
    )
    assert ex.find_customer_by_email(db, "x'; DROP TABLE customers; --") is None
    assert count(db) == 4


def test_top_customers_sums_paid_orders_only(ex, db):
    assert ex.top_customers(db) == [
        ("C-1001", "Dana O'Neil", 12500),  # 5000 + 7500; the 1000 'pending' order is excluded
        ("C-1004", "Sofia Marin", 12000),
        ("C-1002", "Marcus Webb", 2000),  # the 9900 'refunded' order is excluded
    ]


def test_top_customers_respects_the_limit_and_skips_customers_without_paid_orders(ex, db):
    assert [r[0] for r in ex.top_customers(db, 2)] == ["C-1001", "C-1004"]
    assert [r[0] for r in ex.top_customers(db, 10)] == ["C-1001", "C-1004", "C-1002"], (
        "C-1003 never paid"
    )


def test_top_customers_breaks_ties_by_customer_id(ex, db):
    ex.seed_orders(
        db, [("O-7", "C-1002", "2024-03-01", 10000, "paid")]
    )  # C-1002 now also has 12000
    assert [r[0] for r in ex.top_customers(db, 3)] == ["C-1001", "C-1002", "C-1004"]
    assert ex.top_customers(db, 3)[1][2] == 12000


def test_customers_without_orders_is_an_anti_join(ex, db):
    assert ex.customers_without_orders(db) == [("C-1003", "Aiko Tanaka")]
    ex.seed_orders(db, [("O-8", "C-1003", "2024-03-02", 100, "pending")])
    assert ex.customers_without_orders(db) == [], "a pending order is still an order"


def test_revenue_by_month_groups_paid_orders(ex, db):
    assert ex.revenue_by_month(db) == [("2024-01", 7000), ("2024-02", 19500)]


def test_revenue_by_month_is_ordered_oldest_first(ex, db):
    ex.seed_orders(db, [("O-9", "C-1001", "2023-12-31", 100, "paid")])
    assert [m for m, _ in ex.revenue_by_month(db)] == ["2023-12", "2024-01", "2024-02"]


def test_latest_order_per_customer_uses_a_window_function(ex, db):
    assert ex.latest_order_per_customer(db) == [
        ("C-1001", "O-6", "2024-02-20"),
        ("C-1002", "O-4", "2024-02-02"),
        ("C-1004", "O-5", "2024-02-14"),
    ]


def test_latest_order_per_customer_same_day_larger_order_id_wins(ex, db):
    ex.seed_orders(db, [("O-0A", "C-1004", "2024-02-14", 1, "paid")])
    latest = dict((c, o) for c, o, _ in ex.latest_order_per_customer(db))
    assert latest["C-1004"] == "O-5", "'O-5' sorts after 'O-0A'"


def test_running_revenue_accumulates_paid_orders_in_date_order(ex, db):
    assert ex.running_revenue(db, "C-1001") == [("O-1", 5000, 5000), ("O-2", 7500, 12500)]
    assert ex.running_revenue(db, "C-1002") == [("O-3", 2000, 2000)]
    assert ex.running_revenue(db, "C-1003") == []


def test_running_revenue_counts_same_day_orders_one_by_one(ex, db):
    ex.seed_orders(db, [("O-2B", "C-1001", "2024-02-10", 500, "paid")])
    assert ex.running_revenue(db, "C-1001") == [
        ("O-1", 5000, 5000),
        ("O-2", 7500, 12500),
        ("O-2B", 500, 13000),
    ], "ROWS BETWEEN ... CURRENT ROW adds one row at a time, even when dates tie"
