"""Animated diagrams for module 06. Build with: uv run python scripts/build_diagrams.py --only 06_data_and_sql"""

from academy.diagrams import Actor, Chip, Chips, Flow, Go, Msg, Node, Note, Pulse, Row, Sequence

DIAGRAMS = [
    Chips(
        name="m06-many-spellings-one-form",
        title="Many spellings in, one canonical form out",
        subtitle="Normalising means picking ONE representation and converting at the border.",
        rows=[
            Row(
                "phone (raw)",
                [
                    Chip("(415) 555-0101", "rose"),
                    Chip("415.555.0101", "rose"),
                    Chip("1-415-555-0101", "rose"),
                    Chip("+1 415 555 0101 x22", "rose"),
                ],
                "One phone number, four spellings. A join on the raw text finds none of them equal.",
            ),
            Row(
                "normalize_phone",
                [Chip("+14155550101", "green")],
                "E.164: a plus sign, the country code, the digits. Now == and GROUP BY work.",
            ),
            Row(
                "money (raw)",
                [
                    Chip("$1,234.56", "rose"),
                    Chip("1234.56 USD", "rose"),
                    Chip("1.234,56 €", "rose"),
                    Chip("(45.00)", "amber"),
                ],
                "Currency symbols, locale separators and accounting negatives: (45.00) means minus 45.",
            ),
            Row(
                "parse_money",
                [
                    Chip("123456", "green"),
                    Chip("123456", "green"),
                    Chip("123456", "green"),
                    Chip("-4500", "green"),
                ],
                "Integer cents. No floats, so no 1998.9999999999998 surprises.",
            ),
            Row(
                "date (raw)",
                [
                    Chip("03/05/2023", "rose"),
                    Chip("5 Mar 2023", "rose"),
                    Chip("2023-03-05T09:30:00Z", "rose"),
                ],
                "Dates arrive in whatever the exporting tool felt like. 03/05 is March 5th or May 3rd.",
            ),
            Row(
                "normalize_date",
                [Chip("2023-03-05", "green")],
                "ISO 8601 sorts correctly as plain text. Impossible dates raise instead of guessing.",
            ),
        ],
    ),
    Flow(
        name="m06-pipeline",
        title="The cleaning pipeline: nothing is silently lost",
        subtitle="Every row ends up loaded, merged, or quarantined with a reason.",
        col_w=196,
        row_h=140,
        nodes=[
            Node("raw", "Raw export", 0, 0, "teal", sub="csv / json"),
            Node("clean", "Clean", 1, 0, "sky", sub="clean_rows"),
            Node("dedupe", "Dedupe", 2, 0, "sky", sub="dedupe_by_key"),
            Node("validate", "Validate", 3, 0, "sky", sub="Pydantic"),
            Node("db", "SQLite", 4, 0, "teal", sub="upsert", shape="db"),
            Node("rejects", "Quarantine", 3, 1, "rose", sub="rejects.csv"),
        ],
        steps=[
            Go(
                "raw",
                "clean",
                "Raw rows arrive messy: stray spaces, mixed date formats, 'n/a' everywhere.",
                label="text",
            ),
            Go(
                "clean",
                "dedupe",
                "Cleaning makes values consistent. It never raises and never drops a row.",
                label="tidy",
            ),
            Go(
                "dedupe",
                "validate",
                "Duplicates collapse to one survivor, so one customer is one row.",
                label="unique",
            ),
            Go(
                "validate",
                "rejects",
                "Rows that break the schema are set aside WITH the reason, not silently lost.",
                label="bad + why",
                dashed=True,
            ),
            Go(
                "validate",
                "db",
                "Valid rows are upserted in one transaction. Run it twice: same result.",
                label="good",
            ),
            Pulse("db", "Idempotent: a re-run after a crash, or a fresh export, is safe."),
        ],
    ),
    Sequence(
        name="m06-sql-injection",
        title="Why SQL never goes through an f-string",
        subtitle="Parameters keep the query and the data on separate tracks.",
        gap=300,
        actors=[
            Actor("user", "Input", "rose", sub="a form, a CSV cell"),
            Actor("app", "Your code", "sky", sub="python"),
            Actor("db", "SQLite", "teal", sub="the query engine"),
        ],
        steps=[
            Msg(
                "user",
                "app",
                "email = x' OR '1'='1",
                "Someone (or a messy CSV cell) supplies text that happens to contain SQL.",
            ),
            Msg(
                "app",
                "db",
                "WHERE email = 'x' OR '1'='1'",
                "String formatting pastes it into the query, so the database RUNS the user's text.",
            ),
            Msg(
                "db",
                "app",
                "EVERY customer row",
                "The condition is always true. One quote character turned a lookup into a data leak.",
                dashed=True,
            ),
            Note(
                "app",
                "switch to a ? placeholder",
                "The fix is one habit: never build SQL out of values.",
            ),
            Msg(
                "app",
                "db",
                "WHERE email = ?   +   (email,)",
                "The SQL text and the values travel separately. A value can never become code.",
            ),
            Msg(
                "db",
                "app",
                "0 rows",
                "The whole string is compared as data. No match, and no damage.",
                dashed=True,
            ),
        ],
    ),
    Chips(
        name="m06-upsert-idempotent",
        title="Idempotent loads: run it twice, get the same table",
        subtitle="Jobs crash and exports get re-sent. Design the load so re-running is safe.",
        rows=[
            Row(
                "first run",
                [Chip("C-1001", "sky"), Chip("C-1002", "sky"), Chip("C-1003", "sky")],
                "The first load puts three customers in the table. Fine so far.",
            ),
            Row(
                "re-run: INSERT",
                [
                    Chip("C-1001", "sky"),
                    Chip("C-1002", "sky"),
                    Chip("C-1003", "sky"),
                    Chip("C-1001 (dup)", "rose"),
                    Chip("C-1002 (dup)", "rose"),
                    Chip("C-1003 (dup)", "rose"),
                ],
                "No key: the same file loaded again doubles every row. Totals are now wrong, silently.",
            ),
            Row(
                "re-run: INSERT + PK",
                [Chip("IntegrityError: UNIQUE", "rose"), Chip("job dead at row 1", "rose")],
                "With a primary key the re-run crashes instead, and half the batch may be stuck in limbo.",
            ),
            Row(
                "re-run: UPSERT",
                [
                    Chip("C-1001", "green"),
                    Chip("C-1002", "green"),
                    Chip("C-1003", "green"),
                    Chip("0 changed", "amber"),
                ],
                "ON CONFLICT DO UPDATE: same three rows, however often you run it. Changed rows update in place.",
            ),
        ],
    ),
]
