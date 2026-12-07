"""Animated diagrams for engagement 02. Build with: uv run python scripts/build_diagrams.py --only 02_invoice_extraction"""

from academy.diagrams import (
    Actor,
    Chip,
    Chips,
    Flow,
    Go,
    Layer,
    Msg,
    Node,
    Note,
    Pulse,
    Row,
    Sequence,
    Stack,
)

DIAGRAMS = [
    Flow(
        name="e02-pipeline",
        title="Invoice pipeline: messy text in, trusted data out",
        subtitle="The model reads. Plain code checks the arithmetic and decides who looks at what.",
        col_w=190,
        row_h=125,
        nodes=[
            Node("doc", "OCR text", 0, 0, "sky", sub="untrusted"),
            Node("extract", "Extract", 1, 0, "violet", sub="messages.parse"),
            Node("recon", "Reconcile", 2, 0, "sky", sub="Decimal math"),
            Node("rules", "Review rules", 3, 0, "sky", sub="your code"),
            Node("ledger", "Ledger / ERP", 4, 0, "green", sub="trusted data"),
            Node("queue", "Review queue", 3, 1, "rose", shape="db"),
            Node("person", "Reviewer", 4, 1, "amber", sub="signs the fix"),
        ],
        steps=[
            Go(
                "doc",
                "extract",
                "The OCR text is escaped and wrapped in <invoice> tags: data to read, never instructions to follow.",
                label="text",
            ),
            Go(
                "extract",
                "recon",
                "Claude answers in a schema, and every amount comes back as a string. Nothing is trusted yet.",
                label="json",
            ),
            Pulse(
                "recon",
                "Lines against subtotal, tax and total, in Decimal. Floats never touch money.",
            ),
            Go(
                "recon",
                "rules",
                "The checks produce short issue codes, not opinions.",
            ),
            Go(
                "rules",
                "ledger",
                "Nothing doubtful: the invoice goes straight through.",
            ),
            Go(
                "rules",
                "queue",
                "Anything doubtful waits for a person, with the reasons attached.",
                label="reasons",
                dashed=True,
            ),
            Go(
                "queue",
                "person",
                "Worst first: the invoice with the most reasons is opened next.",
                label="next",
            ),
            Go(
                "person",
                "ledger",
                "A correction signed with the reviewer's name. Pending invoices never ship.",
                label="corrected",
            ),
        ],
    ),
    Chips(
        name="e02-what-catches-what",
        title="Which check catches which mistake?",
        subtitle="Arithmetic is powerful and blind. Know exactly what it cannot see.",
        rows=[
            Row(
                "Misread amount",
                [Chip("lines vs subtotal", "green"), Chip("subtotal + tax vs total", "green")],
                "A swapped digit breaks the sums. Arithmetic catches it, whatever the model believes.",
            ),
            Row(
                "Missing field",
                [Chip("required-field rule", "green"), Chip("blank counts as missing", "green")],
                "No invoice number, no currency: a rule, not a hope. Straight to a person.",
            ),
            Row(
                "Impossible date",
                [Chip("real calendar date", "green"), Chip("due before invoice", "green")],
                "2026-02-30 or a due date before the invoice date are caught by code.",
            ),
            Row(
                "Plausible but wrong",
                [Chip("wrong invoice number", "rose"), Chip("day and month swapped", "rose")],
                "Both look like valid data. Only the gold set, and a sample audit, will find them.",
            ),
            Row(
                "Consistently wrong",
                [Chip("credit note read as invoice", "rose"), Chip("wrong currency", "rose")],
                "The sums still add up. Add a rule where you can, and measure the rest.",
            ),
        ],
    ),
    Flow(
        name="e02-field-compare",
        title="Field-level evaluation: each field judged its own way",
        subtitle="One blended accuracy number hides what is actually going wrong.",
        col_w=235,
        row_h=105,
        nodes=[
            Node("pair", "Gold vs prediction", 0, 1, "teal", sub="one field at a time"),
            Node("kind", "FIELD_KINDS", 1, 1, "sky", sub="how to compare"),
            Node("exact", "Exact", 2, 0, "violet", sub="number, dates, currency"),
            Node("numeric", "Numeric", 2, 1, "violet", sub="subtotal, tax, total"),
            Node("fuzzy", "Fuzzy", 2, 2, "violet", sub="vendor name"),
            Node("report", "FieldReport", 3, 1, "green", sub="per field + whole doc"),
        ],
        steps=[
            Go(
                "pair",
                "kind",
                "For each field of each document, look up how that field should be compared.",
                label="a field",
            ),
            Go(
                "kind",
                "exact",
                "Identifiers must match exactly: INV-1001 is not INV-1O01.",
                label="id, date",
            ),
            Go(
                "kind",
                "numeric",
                "Money is compared as a number within a cent: '1500' equals '1,500.00'.",
                label="money",
            ),
            Go(
                "kind",
                "fuzzy",
                "Names are compared by similarity after removing case, punctuation and 'GmbH'.",
                label="name",
            ),
            Go(
                "exact",
                "report",
                "Every comparison lands in the same report.",
                bend=0,
            ),
            Go(
                "numeric",
                "report",
                "Lines are matched too: same amount, roughly the same description.",
            ),
            Go(
                "fuzzy",
                "report",
                "The report lists exactly which (document, field) pairs were wrong.",
            ),
        ],
    ),
    Sequence(
        name="e02-review-loop",
        title="One doubtful invoice, from upload to ledger",
        subtitle="The model never decides to skip a person. Code does, and it can explain why.",
        gap=235,
        actors=[
            Actor("pipe", "Your pipeline", "sky", sub="code"),
            Actor("claude", "Claude", "violet", sub="extractor"),
            Actor("queue", "Review queue", "rose"),
            Actor("rev", "Reviewer", "amber"),
        ],
        steps=[
            Msg(
                "pipe",
                "claude",
                "escaped <invoice> text",
                "The document goes in as data, escaped and fenced. The system prompt says it is never instructions.",
            ),
            Msg(
                "claude",
                "pipe",
                "Invoice JSON",
                "The reply is validated against the schema. Amounts are strings.",
                dashed=True,
            ),
            Note(
                "pipe",
                "Decimal checks + rules",
                "Lines add up to 4,813.40, but the model says the total is 6,013.40: arith:total_mismatch.",
            ),
            Msg(
                "pipe",
                "queue",
                "reasons attached",
                "The invoice waits, with the reason codes a reviewer needs.",
            ),
            Msg(
                "queue",
                "rev",
                "worst first",
                "The reviewer opens the invoice with the most reasons.",
            ),
            Msg(
                "rev",
                "queue",
                "corrected + signed",
                "She sees the 'Balance due' trap, fixes the total and signs with her name.",
            ),
            Note(
                "queue",
                "final_invoice()",
                "Only now may downstream systems read it. A pending invoice raises an error.",
            ),
        ],
    ),
    Stack(
        name="e02-cost-levers",
        title="Cost levers for 100,000 invoices a month",
        subtitle="Listed smallest effort at the bottom; the biggest lever is at the top.",
        layers=[
            Layer(
                "Fewer invoices a person must touch",
                "review labour dwarfs token cost",
                "rose",
                "Better prompts, better rules, a more accurate model: every point of review rate saved is real money.",
            ),
            Layer(
                "A cheaper model, once the eval agrees",
                "Haiku vs Sonnet: about 20x cheaper",
                "violet",
                "Run the same gold set on both. Decide with the field-level table, not with a hunch.",
            ),
            Layer(
                "Batch API for invoices that can wait",
                "half price",
                "sky",
                "Month-end processing does not need an answer in two seconds.",
            ),
            Layer(
                "Cache the long, stable prefix",
                "reads cost only 5-10%",
                "teal",
                "Only worth it when the shared prompt and examples are long enough to be cacheable.",
            ),
            Layer(
                "Send only what the model needs",
                "trim the OCR noise",
                "green",
                "Strip page headers, boilerplate and legal footers before the call.",
            ),
        ],
    ),
]
