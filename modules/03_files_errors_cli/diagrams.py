"""Animated diagrams for module 03. Build with:
uv run python scripts/build_diagrams.py --only 03_files_errors_cli
"""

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
        name="m03-exception-propagation",
        title="An exception travels UP the call stack",
        subtitle="Catch it where you can DO something useful, and translate it on the way up.",
        col_w=225,
        row_h=125,
        nodes=[
            Node("main", "main()", 0, 0.5, "sky", sub="has the one except"),
            Node("load", "load_config()", 1.5, 0.5, "sky", sub="translates the error"),
            Node("parse", "json.loads()", 3, 0.5, "amber", sub="stdlib"),
        ],
        steps=[
            Go("main", "load", "main() calls load_config().", label="call"),
            Go(
                "load",
                "parse",
                "load_config() hands the file's text to json.loads().",
                label="call",
            ),
            Pulse(
                "parse",
                "Bad JSON: json.loads() RAISES JSONDecodeError. Nothing in here catches it.",
            ),
            Go(
                "parse",
                "load",
                "The exception unwinds the stack: the rest of json.loads() is skipped.",
                label="JSONDecodeError",
                dashed=True,
            ),
            Pulse(
                "load",
                "load_config() catches it and raises ConfigError ... from exc, keeping the cause.",
            ),
            Go(
                "load",
                "main",
                "ConfigError keeps the original as __cause__; the traceback shows both.",
                label="ConfigError",
                dashed=True,
            ),
            Pulse(
                "main",
                "main() has the one `except ConfigError`: print a clean message and exit with code 2.",
            ),
        ],
    ),
    Sequence(
        name="m03-with-block",
        title="`with` ALWAYS cleans up, even on an exception",
        subtitle="with open(path) as f:   -- the same guarantee as try / finally.",
        gap=330,
        actors=[
            Actor("code", "Your code", "sky", sub="inside the with block"),
            Actor("cm", "Context manager", "teal", sub="open(path)"),
        ],
        steps=[
            Msg("code", "cm", "__enter__()", "`with` calls __enter__: the file is opened for you."),
            Msg(
                "cm",
                "code",
                "f (the open file)",
                "You receive the file object as `f`.",
                dashed=True,
            ),
            Note(
                "code",
                "body raises ValueError!",
                "Halfway through the block, your code raises an exception.",
            ),
            Msg(
                "code",
                "cm",
                "__exit__(exc info)",
                "Python ALWAYS calls __exit__, even when the block failed.",
            ),
            Note(
                "cm", "closes the file", "The file is closed. A leaked file handle cannot happen."
            ),
            Msg(
                "cm",
                "code",
                "exception continues",
                "Unless __exit__ swallows it, the exception keeps travelling up.",
                dashed=True,
            ),
        ],
    ),
    Flow(
        name="m03-logging-pipeline",
        title="The logging pipeline",
        subtitle="A call becomes a record; level gate, then handler and formatter, then a stream.",
        col_w=185,
        row_h=105,
        nodes=[
            Node("code", "Your code", 0, 0.5, "sky", sub="logger.info()"),
            Node("logger", "Logger", 1.4, 0.5, "violet", sub="gate: INFO"),
            Node("handler", "Handler", 2.8, 0.5, "amber", sub="+ Formatter"),
            Node("out", "Output", 4.1, 0.5, "green", sub="stderr / file"),
            Node("drop", "dropped", 1.4, 1.8, "rose", sub="DEBUG < INFO"),
        ],
        steps=[
            Go(
                "code",
                "logger",
                "Your code calls logger.info('payment ok'): that makes an INFO record.",
                label="INFO",
            ),
            Pulse(
                "logger",
                "The logger compares the record's level with its threshold. INFO >= INFO, so it passes.",
            ),
            Go(
                "logger",
                "handler",
                "The record goes to every handler attached to the logger.",
                label="record",
            ),
            Pulse(
                "handler",
                "The handler's Formatter turns the record into a text line or a JSON object.",
            ),
            Go(
                "handler",
                "out",
                "The line is written to the stream: stderr, a file, or a log collector.",
                label="line",
            ),
            Go(
                "code",
                "drop",
                "A logger.debug(...) call is cheap: the gate drops it before any formatting happens.",
                label="DEBUG",
                dashed=True,
            ),
        ],
    ),
    Stack(
        name="m03-config-precedence",
        title="Where does a setting's value come from?",
        subtitle="The highest layer that defines a value wins. Defaults sit at the bottom.",
        layers=[
            Layer(
                "Arguments you pass in code or CLI flags",
                sub="Settings(max_retries=5)   /   --max-retries 5",
                color="sky",
                caption="Top priority: a value passed for THIS run beats everything below it.",
            ),
            Layer(
                "Environment variables",
                sub="ACME_MAX_RETRIES=4",
                color="violet",
                caption="Next: real environment variables, which is how production and Docker configure apps.",
            ),
            Layer(
                "A .env file",
                sub="ACME_MAX_RETRIES=2   (never committed)",
                color="amber",
                caption="Next: a local .env file, convenient on a laptop. Real env vars override it.",
            ),
            Layer(
                "Defaults in code",
                sub="max_retries: int = 3",
                color="teal",
                caption="Bottom: the default in the Settings class. It is used only when nothing above sets the value.",
            ),
        ],
    ),
    Chips(
        name="m03-jsonl-error-report",
        title="Reading JSONL: one bad line must not sink the file",
        subtitle="One JSON object per line. Read lazily, keep the good lines, report the bad ones with line numbers.",
        rows=[
            Row(
                "lines on disk",
                [
                    Chip('1 {"id": 1}', "green"),
                    Chip('2 {"id": 2}', "green"),
                    Chip("3 {oops", "rose"),
                    Chip("4 [1, 2]", "amber"),
                    Chip('5 {"id": 5}', "green"),
                ],
                "A JSONL file is one JSON document per line, so you can process it one line at a time.",
            ),
            Row(
                "records",
                [
                    Chip('{"id": 1}', "green"),
                    Chip('{"id": 2}', "green"),
                    Chip('{"id": 5}', "green"),
                ],
                "Good lines become records, in order. Blank lines are skipped.",
            ),
            Row(
                "errors",
                [Chip("line 3: invalid JSON", "rose"), Chip("line 4: not an object", "amber")],
                "Bad lines become errors WITH their line number, and the loop keeps going.",
            ),
        ],
    ),
]
