"""Lesson 4 -- SQLite in five minutes: tables, parameters, joins, windows.

    uv run python modules/06_data_and_sql/lesson_04_sql_basics.py

``sqlite3`` ships with Python: no server, no install, a whole database in memory (or one file).
It is also the fastest way to ask questions of a customer's CSV. TS analogy: better-sqlite3.
"""

import sqlite3

from rich.table import Table

from academy.runner import console, header, note, run, step

SCHEMA = """
CREATE TABLE customers (customer_id TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL);
CREATE TABLE orders (
    order_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL REFERENCES customers (customer_id),
    order_date TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    status TEXT NOT NULL
);
"""
CUSTOMERS = [
    ("C-1", "Dana O'Neil", "dana@example.com"),
    ("C-2", "Marcus Webb", "marcus@example.com"),
    ("C-3", "Aiko Tanaka", "aiko@example.test"),
]
ORDERS = [
    ("O-1", "C-1", "2024-01-15", 5000, "paid"),
    ("O-2", "C-1", "2024-02-10", 7500, "paid"),
    ("O-3", "C-2", "2024-01-20", 2000, "paid"),
    ("O-4", "C-2", "2024-02-02", 9900, "refunded"),
]


def table(title: str, columns: list[str], rows: list[tuple]) -> None:
    t = Table(title=title, title_style="bold", header_style="cyan")
    for column in columns:
        t.add_column(column)
    for row in rows:
        t.add_row(*(str(v) for v in row))
    console.print(t)


def main() -> None:
    header(
        "Lesson 4 - SQL basics", f"SQLite {sqlite3.sqlite_version} (window functions need 3.25+)"
    )
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys = ON")  # OFF by default, per connection!
    db.executescript(SCHEMA)
    db.executemany("INSERT INTO customers VALUES (?, ?, ?)", CUSTOMERS)
    db.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", ORDERS)

    step("Parameters: values travel SEPARATELY from the SQL")
    evil = "x' OR '1'='1"
    bad = f"SELECT name FROM customers WHERE email = '{evil}'"  # NEVER do this
    print("f-string SQL :", bad)
    print(
        "  returns    :", db.execute(bad).fetchall(), " <- every customer. That is SQL injection."
    )
    good = db.execute("SELECT name FROM customers WHERE email = ?", (evil,)).fetchall()
    print("? placeholder:", good, " <- the whole string is just data that matches nothing")
    note("Also: a name like O'Neil breaks the f-string version even with no attacker at all.")

    step("A foreign key refuses an order for a customer that does not exist")
    try:
        db.execute("INSERT INTO orders VALUES ('O-9', 'C-404', '2024-03-01', 100, 'paid')")
    except sqlite3.IntegrityError as exc:
        print("IntegrityError:", exc)

    step("JOIN + GROUP BY: revenue per customer (paid only)")
    rows = db.execute(
        """SELECT c.name, COUNT(*) AS orders, SUM(o.amount_cents) AS cents
           FROM customers c JOIN orders o ON o.customer_id = c.customer_id
           WHERE o.status = 'paid' GROUP BY c.customer_id ORDER BY cents DESC"""
    ).fetchall()
    table("paid revenue", ["customer", "orders", "cents"], rows)

    step("LEFT JOIN keeps customers with no match -- and IS NULL finds exactly those")
    rows = db.execute(
        """SELECT c.name, o.order_id FROM customers c
           LEFT JOIN orders o ON o.customer_id = c.customer_id AND o.status = 'paid'
           ORDER BY c.customer_id, o.order_id"""
    ).fetchall()
    table("every customer, with paid orders if any", ["customer", "order"], rows)
    anti = db.execute(
        """SELECT c.name FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id
           WHERE o.order_id IS NULL"""
    ).fetchall()
    print("customers who never ordered (anti-join):", anti)
    note(
        "Put the status filter in ON, not WHERE: in WHERE it would delete the NULL rows and quietly"
    )
    note("turn your LEFT JOIN into an INNER JOIN. Aiko (no orders) would vanish.")

    step("Window functions: keep every row AND add a calculation across related rows")
    rows = db.execute(
        """SELECT customer_id, order_id, order_date, amount_cents,
                  ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC) AS recency,
                  SUM(amount_cents) OVER (PARTITION BY customer_id ORDER BY order_date
                      ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running
           FROM orders ORDER BY customer_id, order_date"""
    ).fetchall()
    table(
        "recency rank and running total per customer",
        ["cust", "order", "date", "cents", "recency", "running"],
        rows,
    )
    note(
        "GROUP BY collapses rows. A window function (OVER) keeps them. recency = 1 means 'latest'."
    )

    step("Dates are just TEXT in SQLite -- ISO 8601 makes that work")
    print(
        db.execute(
            "SELECT strftime('%Y-%m', order_date), SUM(amount_cents) FROM orders WHERE status = 'paid' GROUP BY 1"
        ).fetchall()
    )
    note(
        "'2024-01-15' sorts and groups correctly as text. '01/15/2024' would not. Another reason for ISO."
    )


if __name__ == "__main__":
    run(main)
