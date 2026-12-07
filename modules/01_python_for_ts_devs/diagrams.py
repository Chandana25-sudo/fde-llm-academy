"""Animated diagrams for module 01. Build with:
uv run python scripts/build_diagrams.py --only 01_python_for_ts_devs
"""

from academy.diagrams import (
    Actor,
    Chip,
    Chips,
    Flow,
    Go,
    Link,
    Msg,
    Node,
    Note,
    Pulse,
    Row,
    Sequence,
)

DIAGRAMS = [
    Flow(
        name="m01-decorator-wraps",
        title="A decorator wraps your function",
        subtitle="@timed  ==  fetch = timed(fetch).  The name now points at the wrapper.",
        col_w=250,
        row_h=125,
        nodes=[
            Node("caller", "Your code", 0, 0.5, "sky", sub="fetch(url)"),
            Node("wrapper", "wrapper", 1.5, 0.5, "violet", sub="made by @timed"),
            Node("orig", "original fetch", 3, 0.5, "amber", sub="the def you wrote"),
        ],
        steps=[
            Pulse(
                "wrapper",
                "At definition time @timed runs ONCE and rebinds the name `fetch` to its inner wrapper.",
            ),
            Go(
                "caller",
                "wrapper",
                "You call fetch(url), but the name now points at the wrapper.",
                label="fetch(url)",
            ),
            Pulse("wrapper", "BEFORE work: start a stopwatch (or log, or check a cache)."),
            Go(
                "wrapper",
                "orig",
                "Then the wrapper calls the original with the same arguments.",
                label="fn(*args)",
            ),
            Go(
                "orig",
                "wrapper",
                "The original does its job and returns a value.",
                label="result",
                dashed=True,
            ),
            Pulse("wrapper", "AFTER work: stop the stopwatch, record the time (or retry, or log)."),
            Go(
                "wrapper",
                "caller",
                "The wrapper hands the result back. The caller never noticed.",
                label="result",
                dashed=True,
            ),
        ],
    ),
    Chips(
        name="m01-comprehension-pipeline",
        title="A comprehension is filter + map in one line",
        subtitle="[n * n for n in numbers if n % 2 == 0]   ==   numbers.filter(n => n % 2 === 0).map(n => n * n)",
        rows=[
            Row(
                "numbers",
                [Chip(str(n), "sky") for n in range(1, 7)],
                "`for n in numbers` walks the source one item at a time.",
            ),
            Row(
                "if n % 2 == 0",
                [Chip("2", "teal"), Chip("4", "teal"), Chip("6", "teal")],
                "The trailing `if` is the FILTER: odd numbers are dropped here.",
            ),
            Row(
                "n * n",
                [Chip("4", "green"), Chip("16", "green"), Chip("36", "green")],
                "The expression at the FRONT is the MAP: it runs on every survivor.",
            ),
            Row(
                "result",
                [Chip("[4, 16, 36]", "amber")],
                "A brand-new list. Use ( ) for a lazy generator, { } for a set or dict.",
            ),
        ],
    ),
    Sequence(
        name="m01-generator-lazy",
        title="A generator runs only when asked",
        subtitle="for n in count_up(2):  -- the function body is paused between values.",
        gap=330,
        actors=[
            Actor("loop", "for loop", "sky", sub="your code"),
            Actor("gen", "generator", "violet", sub="count_up(2)"),
        ],
        steps=[
            Msg(
                "loop",
                "gen",
                "next()",
                "The loop asks for a value. Until now the generator body had not run at all.",
            ),
            Note(
                "gen",
                "runs until `yield 1`",
                "The body runs top to bottom until it reaches the first yield.",
            ),
            Msg(
                "gen",
                "loop",
                "yield 1",
                "yield hands back a value and PAUSES the function, local variables and all.",
                dashed=True,
            ),
            Note("loop", "loop body uses 1", "Your loop body runs with that value."),
            Msg(
                "loop",
                "gen",
                "next()",
                "Next iteration: the generator resumes exactly where it paused.",
            ),
            Msg(
                "gen",
                "loop",
                "yield 2",
                "It hands back the second value and pauses again.",
                dashed=True,
            ),
            Msg("loop", "gen", "next()", "A third request resumes the paused function once more."),
            Msg(
                "gen",
                "loop",
                "StopIteration",
                "The function ends, so it raises StopIteration. `for` hides this and exits cleanly.",
                dashed=True,
            ),
        ],
    ),
    Flow(
        name="m01-mutable-default",
        title="The mutable-default trap",
        subtitle="def add(item, bucket=[])  -- the default list is built ONCE, when `def` runs.",
        col_w=215,
        row_h=120,
        nodes=[
            Node("c1", "add('a')", 0, 0, "sky", sub="call 1"),
            Node("c2", "add('b')", 0, 1, "sky", sub="call 2"),
            Node("bucket", "bucket = []", 1.7, 0.5, "rose", sub="ONE shared list", shape="db"),
            Node("fix", "bucket=None", 3.5, 0.5, "green", sub="new list per call"),
        ],
        links=[Link("bucket", "fix", label="the fix", dashed=True)],
        steps=[
            Pulse(
                "bucket",
                "When `def` executes, Python evaluates the default [] right then and keeps that single list.",
            ),
            Go("c1", "bucket", "Call 1 appends to the shared default list.", label="append 'a'"),
            Go(
                "c2",
                "bucket",
                "Call 2 gets the SAME list, which already holds 'a'. The calls are not independent.",
                label="append 'b'",
            ),
            Pulse("bucket", "Result: ['a', 'b'] on the second call. State leaks between calls."),
            Pulse(
                "fix",
                "Fix: default to None, then write `bucket = [] if bucket is None else bucket` in the body.",
            ),
        ],
    ),
]
