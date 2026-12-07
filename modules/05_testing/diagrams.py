"""Animated diagrams for module 05. Build with: uv run python scripts/build_diagrams.py --only 05_testing"""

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
    Stack(
        name="m05-test-pyramid",
        title="The test pyramid for an LLM app",
        subtitle="Many cheap tests at the bottom, a few expensive ones at the top.",
        layers=[
            Layer(
                "Evals: real model, real data, graded",
                "tens to hundreds of cases - scheduled - costs money (module 11)",
                "violet",
                "Top: a small, SEPARATE eval set judges what the model does. Slow, costs money, run on a schedule.",
            ),
            Layer(
                "Wire tests: real SDK, fake network",
                "mock_api, httpx.MockTransport - milliseconds",
                "amber",
                "Next: a few tests that check what goes over the wire and how the real SDK reacts to errors.",
            ),
            Layer(
                "Unit tests with fakes",
                "FakeAnthropic, FakeClock, tmp_path - hundreds, every commit",
                "green",
                "Most of your logic lives here: prompts built, replies parsed, retries, caching, routing.",
            ),
            Layer(
                "Pure functions",
                "parse, clean, validate, format - thousands, instant",
                "teal",
                "The base: pure functions with no I/O. Cheapest to write, fastest to run, parametrize them.",
            ),
        ],
    ),
    Sequence(
        name="m05-fixture-lifecycle",
        title="A fixture's life: setup, test, teardown",
        subtitle="Everything before `yield` is setup. Everything after it runs once the test is done.",
        gap=260,
        actors=[
            Actor("pytest", "pytest", "slate", sub="the runner"),
            Actor("fx", "fixture db()", "teal", sub="@pytest.fixture"),
            Actor("test", "test_save(db)", "sky", sub="your test"),
        ],
        steps=[
            Msg(
                "pytest",
                "fx",
                "call db()",
                "The test asks for a parameter named db, so pytest runs that fixture first.",
            ),
            Note("fx", "open in-memory DB", "Code before the yield is SETUP (beforeEach)."),
            Msg(
                "fx",
                "pytest",
                "yield conn",
                "yield hands the value over and pauses the fixture right there.",
                dashed=True,
            ),
            Msg(
                "pytest",
                "test",
                "test_save(db=conn)",
                "pytest passes the value in as the test argument.",
            ),
            Note("test", "assert ...", "The test runs. Pass or fail, the fixture is not told."),
            Msg(
                "test",
                "pytest",
                "passed / failed",
                "The test finishes and reports back.",
                dashed=True,
            ),
            Msg(
                "pytest",
                "fx",
                "resume after yield",
                "pytest always resumes the fixture afterwards, even when the test failed.",
            ),
            Note("fx", "conn.close()", "Code after the yield is TEARDOWN (afterEach / finally)."),
        ],
    ),
    Flow(
        name="m05-inject-dependency",
        title="Dependency injection: the same function, two worlds",
        subtitle="The function never builds its own clients, so a test can hand it fakes.",
        col_w=230,
        row_h=120,
        nodes=[
            Node("main", "Production main()", 0, 0, "sky", sub="builds real clients"),
            Node("test", "pytest test", 0, 1, "slate", sub="builds fakes"),
            Node("fn", "triage_ticket", 1.5, 0.5, "sky", sub="(http, claude, cache)"),
            Node("real", "Real network", 3, 0, "amber", sub="httpx + Claude API"),
            Node("fake", "Test doubles", 3, 1, "green", sub="fake HTTP + fake Claude"),
        ],
        steps=[
            Go(
                "main",
                "fn",
                "In production, main() creates the real clients once and passes them in.",
                label="real clients",
            ),
            Go(
                "fn",
                "real",
                "The function talks to the real network: slow, billed, sometimes flaky.",
                label="calls",
            ),
            Go(
                "test",
                "fn",
                "A test passes fakes in instead. The function cannot tell the difference.",
                label="fakes",
            ),
            Go(
                "fn",
                "fake",
                "Instant, free and repeatable, and the fake can fail on command (429, 503).",
                label="calls",
            ),
            Pulse(
                "fake",
                "Afterwards the test asserts on what the fakes recorded: client.calls, seen requests.",
            ),
        ],
    ),
    Chips(
        name="m05-failure-anatomy",
        title="Anatomy of a pytest failure",
        subtitle="Read it top to bottom, then trust the last line.",
        rows=[
            Row(
                "which test",
                [Chip("____ test_bug_inside_our_code ____", "slate")],
                "The banner names the failing test. Everything below it belongs to that test.",
            ),
            Row(
                "where",
                [
                    Chip("> assert reorder(STOCK, 'cap') == 20", "amber"),
                    Chip("test_inventory.py:13", "slate"),
                ],
                "The > arrow marks the exact line that raised, with its source and file:line.",
            ),
            Row(
                "inputs",
                [Chip("stock = {'pen': 5}", "sky"), Chip("sku = 'cap'", "sky")],
                "When the failure is inside your code, pytest prints the arguments of that function.",
            ),
            Row(
                "why",
                [Chip("E  KeyError: 'cap'", "rose"), Chip("inventory.py:2", "slate")],
                "The E lines say WHY. Ends in your code = a bug; ends in the test = a wrong expectation.",
            ),
        ],
    ),
]
