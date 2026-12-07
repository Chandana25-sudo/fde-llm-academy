# Module 06 · Messy customer data & SQL

> **Phase:** Python  ·  **Time:** ~6 h  ·  **Needs:** modules 01–03 (Python basics, types & Pydantic, files & errors)  ·  **API key:** not required (offline mode)
>
> 🎬 Animated diagrams loop on their own. 🧪 Everything runs offline, on fake customers. ✅ The tests are your progress bar.

## 🎯 By the end of this module you can

- **profile** a CSV/JSON export (encoding, headers, shapes of a column) before you touch it
- **normalise** phone numbers, money, dates and unicode text to one canonical form each
- say why money is stored as **integer cents**, and parse `"€1.234,56"` into it
- **validate** rows with Pydantic and **quarantine** the failures with reasons, instead of crashing or silently dropping them
- **deduplicate** records by a key, with a rule for which duplicate survives
- build a small **SQLite** schema with constraints and query it with **parameterised** SQL: joins, aggregates, window functions
- write an **idempotent load** (upsert) and prove it by running it twice

> [!NOTE]
> **Why an FDE cares:** the pitch deck says "we'll build an AI assistant over your customer data".
> Week one, the customer sends a spreadsheet. Three phone formats, two date formats, `n/a` in the
> money column, the same company entered four ways, and a name with an invisible character that
> makes your join silently miss. Everything you build afterwards (RAG, agents, evals) is only as
> good as this layer. FDEs spend more of their first month here than anywhere else, and it is the
> work the customer notices *least* when it is right and *most* when it is wrong.

---

## 1. The big picture: raw → clean → validate → load

Customer data is never clean, so the job is a **pipeline** with one rule: *every row ends up
somewhere you can explain* — loaded, merged into a duplicate, or quarantined with a reason.

```mermaid
flowchart LR
    RAW["Raw export<br/>csv / json"] --> CLEAN["clean_rows<br/>normalise every field"]
    CLEAN --> DEDUPE["dedupe_by_key<br/>one survivor per key"]
    DEDUPE --> VALIDATE{"validate_rows<br/>fits the schema?"}
    VALIDATE -->|"yes"| LOAD["load_idempotent<br/>upsert in one transaction"]
    VALIDATE -->|"no"| QUAR["quarantine<br/>row + reasons"]
    LOAD --> DB[("SQLite")]
    QUAR --> BACK["back to the customer<br/>to fix at the source"]
```

Watch the same pipeline animate:

![The cleaning pipeline](assets/m06-pipeline.svg)

1. Raw rows arrive messy: stray spaces, mixed date formats, `n/a` everywhere.
2. **Clean** makes values consistent. It never raises and never drops a row.
3. **Dedupe** collapses duplicates to one survivor, so one customer is one row.
4. **Validate** sets aside rows that break the schema, *with the reason*.
5. Valid rows are **upserted** in one transaction. Run it twice: same result.
6. The load is idempotent, so a re-run after a crash (or a fresh export) is safe.

Run lesson 5 and you will see the reconciliation line this produces on the sample file:
`read 18 | merged 2 | rejected 6 | in database 10`. Those four numbers add up. When they do not,
you have lost data, and you want to know *before* the customer does.

> [!TIP]
> **TypeScript analogy.** The pipeline is `rows.map(clean).filter(...)` into `zod.safeParse` into
> a Prisma `upsert`. The difference is scale and honesty: here you keep the rows that fail.

## 2. Look before you clean

Fixing data you have not looked at is how you "fix" the wrong thing. First, read the file
*correctly*:

```python
import csv

with open("customers_raw.csv", encoding="utf-8-sig", newline="") as handle:  # BOM + CRLF safe
    rows = list(csv.DictReader(handle))  # one dict per row
```

| Gotcha | What you see | Fix |
|---|---|---|
| Spreadsheet **BOM** | first header is `'\ufeffCustomer ID'` | `encoding="utf-8-sig"` |
| **CRLF** line endings, quoted newlines | blank lines, split cells | `newline=""` and the `csv` module — never `line.split(",")` |
| **Short rows** | missing cells are `None`, not `""` | cleaners must accept `None` |
| **Long rows** | overflow cells land under the key `None` (a *list*) | skip non-string keys |
| **Header drift** | `E-mail`, `Email Address`, `email` | normalise, then alias (exercise 4) |

Then **profile by shape**: replace every digit with `9` and every letter with `a`, and count.

```python
shape("(415) 555-0101")  # -> '(999) 999-9999'
```

On the sample file, the *Phone* column has **13 different shapes**. You now know exactly which
rules to write, and which values (`'call after 5pm'`) no rule should touch.

> [!TIP]
> Always `print(repr(value))`, not `print(value)`. `repr` shows doubled spaces, `\xa0` (a
> non-breaking space) and zero-width characters that `print` hides. Lesson 1 shows the
> "same-looking but not equal" bug live.

## 3. Normalise: many spellings in, one form out

Pick **one canonical form per kind of value** and convert at the border. Store only that.

![Many spellings in, one canonical form out](assets/m06-many-spellings-one-form.svg)

1. One phone number arrives in four spellings; a join on the raw text finds none of them equal.
2. `normalize_phone` gives one E.164 form (`+14155550101`), so `==` and `GROUP BY` work.
3. Money arrives with symbols, locale separators and accounting negatives: `(45.00)` is minus 45.
4. `parse_money` returns **integer cents**: no floats, no `1998.9999999999998`.
5. Dates arrive in whatever the exporting tool felt like. `03/05` is March 5th or May 3rd.
6. `normalize_date` outputs ISO 8601, which also sorts correctly as plain text.

| Kind | Canonical form | The trap |
|---|---|---|
| Text | NFKC-normalised, single spaces, no invisible characters | `"Zoë"` can be one character or two (`e` + a combining mark); they look identical and `!=` |
| Phone | **E.164**: `+` country code digits, at most 15 digits | `555-0123` has no area code. Return `None`; never invent one |
| Money | **integer cents** (what Stripe does) | `19.99 * 100` is `1998.9999999999998`; `1,234` is $1,234 in the US and 1.234 in Germany |
| Date | **ISO 8601** `YYYY-MM-DD` | `03/04/2024` is two different days; Excel stores dates as numbers (`45000` is 2023-03-15) |
| Email / id | lower-case / upper-case, trimmed | do **not** title-case *names*: `O'Neil`, `van der Berg`, `McDonald` |

```python
from decimal import Decimal

19.99 * 100  # 1998.9999999999998  (binary floating point)
Decimal("19.99") * 100  # Decimal('1999.00')  (exact)
```

Ambiguity is a *business* question, not a coding one. Make a rule, **write it down**, and ask the
customer to confirm it: "slashes are US order (month first), dots are day first — correct?" A
silently wrong date is far worse than a loud `ValueError`.

> [!TIP]
> **TypeScript analogy.** `unicodedata.normalize("NFKC", s)` is `s.normalize("NFKC")`.
> `Decimal` is `big.js` / `decimal.js`. E.164 is what `libphonenumber-js` outputs — in real
> projects use a phone library; exercise 1 is the simplified, North-America-first version so you
> understand what such a library is doing.

## 4. Clean vs validate — keep them apart

- **Cleaning** makes values *consistent*. It is forgiving, never raises, and never drops a row.
- **Validation** decides whether a row is *acceptable*. It is strict, and never fixes anything.

What do you do with a cell that is still wrong after cleaning? Decide per field, once:

```mermaid
flowchart TD
    START(["A cell looks wrong"]) --> Q{"What kind of wrong?"}
    Q -->|"only the formatting differs"| FIX["Normalise it<br/>trim, case, E.164, ISO date, cents"]
    Q -->|"optional field, unparseable"| NUL["Store NULL<br/>and count it in the report"]
    Q -->|"required field, unparseable"| REJ["Quarantine the whole row<br/>with the reason"]
    Q -->|"ambiguous, like 03/04/2024"| ASK["Ask the customer for the rule<br/>and write it down"]
```

**Pydantic** (module 02) is the validator: `model_validate` is zod's `safeParse` (here it raises
a `ValidationError`, which you catch). It reports **every** problem in a row, not just the first:

```python
good, rejected = [], []
for index, row in enumerate(rows):
    try:
        good.append(CustomerRecord.model_validate(row))
    except ValidationError as exc:
        reasons = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()]
        rejected.append(RejectedRow(index, row, reasons))  # keep it, with the reasons
```

A reject list is a **deliverable**: it is exactly what the customer needs to fix their source
system. Lesson 3 walks through it; **Exercise 6** builds it.

## 5. Deduplicate (and decide who survives)

Duplicates are the same real-world thing entered twice: `Marcus.Webb@Example.COM` and
`marcus.webb@example.com`, or two CRM ids for one person. Three decisions:

| Decision | Example |
|---|---|
| **Key** — what makes two rows "the same"? | normalised email (after cleaning!) |
| **Survivor** — which duplicate wins? | the most complete row, or the most recently updated |
| **Fill** — borrow blanks from the losers? | winner has no phone, a loser does: keep the phone |

```python
dedupe_by_key(rows, key=lambda r: r["email"], prefer=completeness, fill_missing=True)
```

Rows with **no key** (a blank email) must never be merged with each other: `None == None` is how
two unrelated customers become one. **Exercise 5** has a test for exactly that. Exact keys come
first; fuzzy matching ("Acme Inc." vs "ACME, Incorporated") is a later, riskier layer.

## 6. SQLite in an afternoon

`sqlite3` ships with Python: no server, no install, a whole database in memory (`":memory:"`)
or in one file. It is also the fastest way to ask questions of a customer's CSV. The sample
schema (given to you in `exercises.py` as `SCHEMA`):

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : "places"
    CUSTOMERS {
        text customer_id PK
        text name
        text email UK
        text phone "E.164 or NULL"
        text signup_date "ISO 8601 text"
        text plan "free, pro, enterprise"
        int arr_cents "annual revenue in cents"
    }
    ORDERS {
        text order_id PK
        text customer_id FK
        text order_date "ISO 8601 text"
        int amount_cents
        text status "paid, refunded, pending"
    }
```

Constraints are your **last line of defence**: they catch what your code missed.

```sql
plan       TEXT NOT NULL CHECK (plan IN ('free', 'pro', 'enterprise')),
customer_id TEXT NOT NULL REFERENCES customers (customer_id)
```

> [!WARNING]
> Three SQLite surprises. (1) **Foreign keys are OFF** by default; each connection must run
> `PRAGMA foreign_keys = ON`. (2) **Column types are suggestions**: SQLite will store `'abc'` in an
> `INTEGER` column unless a `CHECK` (or a `STRICT` table, SQLite 3.37+) says no. (3) **There is no
> date type**: store ISO 8601 text and `strftime` it. (Python 3.12 deprecated the built-in
> date adapters anyway.)

## 7. Parameterised queries: never format SQL

```python
db.execute(f"SELECT * FROM customers WHERE email = '{email}'")  # ❌ injection, and breaks on O'Neil
db.execute("SELECT * FROM customers WHERE email = ?", (email,))  # ✅ the value can never become SQL
```

![Why SQL never goes through an f-string](assets/m06-sql-injection.svg)

1. Someone (or a messy CSV cell) supplies text that happens to contain SQL.
2. String formatting pastes it into the query, so the database **runs** the user's text.
3. The condition is always true: one quote character turned a lookup into a data leak.
4. The fix is one habit: never build SQL out of values.
5. With a `?` placeholder the SQL text and the values travel separately.
6. The whole string is compared as data: no match, and no damage.

`?` placeholders are for **values**. Table and column names cannot be parameters; if you must
choose one dynamically, pick it from a hard-coded allow-list. This holds for *internal* tools
too: the "attacker" is often just an apostrophe in a name.

> [!TIP]
> **TypeScript analogy.** This is `db.prepare("... WHERE email = ?").get(email)` in
> better-sqlite3, or tagged-template helpers in `postgres`/`sql`. Same rule, same reason.

## 8. Joins, aggregates, window functions

| Tool | Question it answers | Shape of the result |
|---|---|---|
| `JOIN` | "give me each order with its customer's name" | one row per matching pair |
| `LEFT JOIN … WHERE b.id IS NULL` | "which customers have **no** orders?" (anti-join) | customers only |
| `GROUP BY` + `SUM`/`COUNT` | "revenue per customer, per month" | **fewer** rows: one per group |
| Window: `ROW_NUMBER() OVER (PARTITION BY …)` | "each customer's **latest** order" | **every** row, plus a calculation |
| Window: `SUM(x) OVER (ORDER BY …)` | "running total" | every row, plus the running figure |

```sql
-- each customer's most recent order: rank within the customer, keep rank 1
SELECT customer_id, order_id, order_date
FROM (
    SELECT customer_id, order_id, order_date,
           ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC, order_id DESC) AS rn
    FROM orders
)
WHERE rn = 1;
```

> [!WARNING]
> **The LEFT JOIN trap.** `LEFT JOIN orders o ON … WHERE o.status = 'paid'` quietly deletes every
> customer with no orders: the `WHERE` filters out their `NULL` rows, and your outer join became an
> inner join. Put conditions on the *right-hand* table in the `ON` clause. Lesson 4 shows it.
> Also: a running total needs `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`; the default frame
> treats rows with equal sort values as one group and over-counts ties.

Window functions need **SQLite 3.25+** (2018). Check yours:
`python -c "import sqlite3; print(sqlite3.sqlite_version)"`. **Exercise 8** has six small queries.

## 9. Idempotent loads: run it twice, get the same table

Jobs crash at row 8,000 of 10,000. Customers re-send "the corrected file". Your load must be
safe to run again. **Idempotent** means: *same input, same final state, however many times.*

![Idempotent loads](assets/m06-upsert-idempotent.svg)

1. The first load puts three customers in the table. Fine so far.
2. A plain `INSERT` re-run, with no key, doubles every row. Totals are wrong, silently.
3. With a primary key the re-run crashes instead, and the batch may be half-applied.
4. `ON CONFLICT DO UPDATE` leaves the same three rows however often you run it.

```sql
INSERT INTO customers (customer_id, name, email, ...)
VALUES (:customer_id, :name, :email, ...)
ON CONFLICT (customer_id) DO UPDATE SET
    name = excluded.name, email = excluded.email, ...
WHERE customers.name IS NOT excluded.name OR customers.email IS NOT excluded.email OR ...
```

- `excluded` is the row you *tried* to insert; the bare column is the row already there.
- The `WHERE` makes an unchanged row a true **no-op**, so `cursor.rowcount` counts only the rows
  that were new or really changed. Re-running reports **0**: a result you can assert on.
- Compare with `IS NOT`, not `!=`: `NULL != NULL` is *unknown* in SQL, `NULL IS NOT NULL` is false.
- Wrap the batch in `with conn:` so it is **all or nothing**: commit if the loop finishes, roll
  back everything on an exception.

> [!WARNING]
> `INSERT OR REPLACE` looks like an upsert but **deletes the old row and inserts a new one**: it
> wipes columns you did not mention and can trigger cascading deletes. Use `ON CONFLICT … DO UPDATE`
> (SQLite 3.24+).

**Exercise 7** builds `load_idempotent`.

## 10. Where does Claude fit?

Not first. Deterministic rules are free, fast, testable and explainable; an LLM call is none of
those. The usual order of play:

1. **Rules** for everything with a pattern (this module): phones, dates, money, casing.
2. **Validation** to find what the rules could not fix. That list is small and precise.
3. **Claude for the long tail** *of that list*: free-text addresses, "is `Acme Corp.` the same
   company as `ACME Corporation Ltd`?", "which plan is `gold-ish`?". Ask for structured output
   (module 08), then run the answer through the **same** Pydantic model and the same quarantine.
4. **Evals** (module 11) to measure it, and a human on the low-confidence rows.

And remember customer data is full of PII: check the customer's policy *before* sending any of it
to an API, and log counts, not contents.

## 11. Things that changed / common traps

| Old habit | Now |
|---|---|
| `float` for money | integer cents (or `Decimal`) |
| `sqlite3` date/datetime auto-adapters | **deprecated in Python 3.12**: store ISO 8601 strings yourself |
| `INSERT OR REPLACE` as "upsert" | `INSERT … ON CONFLICT (key) DO UPDATE` |
| Assuming foreign keys are enforced | `PRAGMA foreign_keys = ON` on **every** connection |
| `conn.executescript(...)` mid-transaction | it **commits first**; use it for schema setup only |
| `except Exception: continue` to "handle" bad rows | collect the row and the reason; report counts |
| Cleaning a file in place | keep the raw file untouched; the cleaned data is *derived* and re-creatable |

---

## 🧪 Run the lessons

All five run **offline** on the fictional files in [`data/`](data/) (`customers_raw.csv`,
`orders_raw.json`) or on inline data. They need no API key, because this module has no model in
it: it is the foundation the next ones stand on.

| # | Command | You will see |
|---|---|---|
| 1 | `uv run python modules/06_data_and_sql/lesson_01_profile_the_mess.py` | the BOM, `None` cells, 13 phone shapes, text that looks equal but is not, a JSON field holding five types |
| 2 | `uv run python modules/06_data_and_sql/lesson_02_normalise.py` | float money going wrong, `03/04/2024` read two ways, NFKC at work |
| 3 | `uv run python modules/06_data_and_sql/lesson_03_validate_and_quarantine.py` | Pydantic reporting every error, then a reject list |
| 4 | `uv run python modules/06_data_and_sql/lesson_04_sql_basics.py` | injection happening and not happening, joins, windows |
| 5 | `uv run python modules/06_data_and_sql/lesson_05_idempotent_pipeline.py` | the whole pipeline, three runs, and the reconciliation line |

## 🛠 Your exercises

Open [`exercises.py`](exercises.py). Everything above the first exercise is **given**
(`clean_text`, `is_missing`, the alias tables, the `CustomerRecord` model, `SCHEMA`, `connect()`).
Each function below it is a stub. Work top to bottom, running the tests as you go:

```bash
uv run academy test 6        # stops at the first failure, with a readable message
```

| # | Function | Teaches |
|---|---|---|
| 1 | `normalize_phone` | one canonical form; refusing to guess |
| 2 | `parse_money` | integer cents; the decimal-separator ambiguity; no floats |
| 3 | `normalize_date` | ISO 8601; loud errors for impossible dates |
| 4 | `clean_rows` | header aliases; cleaners that never raise; `None` for "missing" |
| 5 | `dedupe_by_key` | keys, survivors, filling blanks; never mutating the input |
| 6 | `validate_rows` | Pydantic errors → a reject list with reasons |
| 7 | `load_idempotent` | upsert, change detection with `IS NOT`, all-or-nothing transactions |
| 8 | six query functions | `?` parameters, joins, anti-join, `GROUP BY`, `ROW_NUMBER`, running `SUM` |

> [!TIP]
> The tests build every database **in memory** and every input inline: no files, no clock, no
> network. That is not a shortcut, it is how you keep data code testable (module 05). Exercise 8's
> tests even try an injection string and an email containing an apostrophe.

When you are done (or truly stuck), compare with [`solutions.py`](solutions.py).
`make solutions` proves the reference answers pass every test.

## ✅ Checkpoint — can you answer these without looking?

<details>
<summary><b>1.</b> Why store money as integer cents instead of a float?</summary>

Binary floats cannot represent most decimal fractions: `19.99 * 100` is `1998.9999999999998`,
and errors accumulate when you sum thousands of rows. Integer cents (or `Decimal`) are exact,
compare with `==`, and are what payment APIs use.
</details>

<details>
<summary><b>2.</b> A column contains <code>03/04/2024</code>. What date is it, and what do you do?</summary>

It depends on the exporting system's locale: March 4th (US) or April 3rd (Europe). You cannot tell
from the value alone. Check other rows (`13/04/2024` can only be day-first), then **ask the
customer**, write the rule down, and make the parser raise on anything that does not fit it.
</details>

<details>
<summary><b>3.</b> Why is <code>f"... WHERE email = '{email}'"</code> wrong even in an internal tool?</summary>

The value becomes part of the SQL text. A name like `O'Neil` breaks the query with no attacker at
all, and `x' OR '1'='1` returns every row. With `WHERE email = ?` and `(email,)` the SQL and the
value travel separately, so a value can never be interpreted as code.
</details>

<details>
<summary><b>4.</b> What makes a load idempotent, and why does it matter at row 8,000 of 10,000?</summary>

Loading the same input twice leaves the same table: key every row (primary key), use
`ON CONFLICT … DO UPDATE` instead of `INSERT`, and wrap the batch in one transaction. When the job
dies at row 8,000 you can simply re-run it: no duplicates, no manual cleanup, no half-applied batch.
</details>

<details>
<summary><b>5.</b> Your <code>LEFT JOIN orders … WHERE orders.status = 'paid'</code> stopped returning customers who never ordered. Why?</summary>

Customers with no orders have `NULL` in every `orders` column, and `NULL = 'paid'` is not true, so
the `WHERE` removes them: the outer join became an inner join. Move the condition into the `ON`
clause (`ON o.customer_id = c.customer_id AND o.status = 'paid'`).
</details>

<details>
<summary><b>6.</b> Two rows both have a blank email. Should <code>dedupe_by_key(key=email)</code> merge them?</summary>

No. A blank key means "unknown", not "the same". Merging on `None` would fuse unrelated customers.
Rows without a key stay as they are, and validation (which requires an email) rejects them
with a reason instead.
</details>

## 🧭 FDE field notes

- **Never edit the raw file.** Keep the customer's export byte-for-byte, and make the cleaned data
  a *derived*, re-creatable artefact. When they say "that number looks wrong", you can trace it.
- **Count at every stage.** "Read 18, merged 2, rejected 6, loaded 10" is the sentence that builds
  trust. Rows that vanish between stages are how you lose a customer's confidence.
- **Quarantine, don't drop.** The reject file, with a reason per row, is often the most valuable
  thing you hand over: it is a to-do list for fixing *their* source system.
- **Write the locale and format rules down** (dates, decimal separators, phone defaults) and have
  the customer confirm them. "We assumed month-first" in a one-page doc saves a week of arguing.
- **Make the load idempotent on day one**, while the data is small. Retrofitting upserts after a
  duplicate-data incident, with the customer watching, is painful.
- **Customer data is PII.** Share samples sparingly, never paste real rows into tickets or prompts,
  and agree with the customer what may be sent to an LLM provider before you build anything on it.

## ➡ Next

[Module 07 · Claude API basics](../07_claude_api_basics/README.md) — you can now get customer
data into a clean, validated, queryable shape. Next you send it to Claude and read what comes back.
