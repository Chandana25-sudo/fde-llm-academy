"""Animated diagrams for module 02. Build with:
uv run python scripts/build_diagrams.py --only 02_types_and_pydantic
"""

from academy.diagrams import Chip, Chips, Flow, Go, Layer, Node, Pulse, Row, Stack

DIAGRAMS = [
    Stack(
        name="m02-guarantee-ladder",
        title="How much does each tool guarantee?",
        subtitle="From 'anything goes' up to 'validated, converted and documented'.",
        layers=[
            Layer(
                "Pydantic BaseModel",
                sub="parses, validates, converts, exports JSON Schema",
                color="violet",
                caption="Pydantic checks untrusted data at RUNTIME, converts it, and can export a JSON Schema.",
            ),
            Layer(
                "dataclass",
                sub="__init__, __repr__, __eq__ for free; no checks",
                color="teal",
                caption="A dataclass gives you a real class with generated methods, but trusts what you pass in.",
            ),
            Layer(
                "TypedDict / Protocol / type hints",
                sub="checked by pyright or mypy only",
                color="amber",
                caption="Type hints describe the shape for the type checker. At runtime they cost nothing and check nothing.",
            ),
            Layer(
                "plain dict / Any",
                sub="a typo in a key is found in production",
                color="rose",
                caption="A bare dict accepts anything. This is where most 'KeyError at 2am' bugs start.",
            ),
        ],
    ),
    Flow(
        name="m02-validation-pipeline",
        title="Raw data in, clean object or a precise error out",
        subtitle="Ticket.model_validate(data)  --  the zod .parse() of Python.",
        col_w=230,
        row_h=125,
        nodes=[
            Node("raw", "Raw input", 0, 0.5, "sky", sub="dict / JSON / CSV row"),
            Node("model", "Pydantic model", 1.5, 0.5, "violet", sub="Ticket"),
            Node("ok", "Ticket object", 3, 0, "green", sub="typed and clean"),
            Node("err", "ValidationError", 3, 1, "rose", sub=".errors()"),
        ],
        steps=[
            Go(
                "raw",
                "model",
                "Untrusted data arrives from an API, a CSV or an LLM.",
                label="validate",
            ),
            Pulse(
                "model",
                "Pydantic converts types ('5' becomes 5), checks constraints and runs your validators.",
            ),
            Go(
                "model",
                "ok",
                "Every field passes: you get a typed object with the right Python types.",
                label="valid",
            ),
            Go(
                "model",
                "err",
                "Any failure: ONE error listing EVERY bad field, with its path and a reason.",
                label="invalid",
                dashed=True,
            ),
            Pulse(
                "err",
                "Catch it, log .errors(), and tell the sender (or the LLM) exactly what to fix.",
            ),
        ],
    ),
    Chips(
        name="m02-lax-vs-strict",
        title="Lax mode converts, strict mode refuses",
        subtitle="Same four inputs, same target types, two different modes.",
        rows=[
            Row(
                "input -> type",
                [
                    Chip('"42" -> int', "sky"),
                    Chip('"true" -> bool', "sky"),
                    Chip("3.0 -> int", "sky"),
                    Chip("5.5 -> int", "sky"),
                ],
                "Data from the outside world is often the right VALUE in the wrong TYPE.",
            ),
            Row(
                "lax (default)",
                [
                    Chip("42", "green"),
                    Chip("True", "green"),
                    Chip("3", "green"),
                    Chip("int_from_float", "rose"),
                ],
                "Lax mode converts what is safe. 5.5 would lose information, so it is still rejected.",
            ),
            Row(
                "strict",
                [
                    Chip("int_type", "rose"),
                    Chip("bool_type", "rose"),
                    Chip("int_type", "rose"),
                    Chip("int_type", "rose"),
                ],
                "strict=True refuses every conversion: only an actual int passes as an int.",
            ),
        ],
    ),
    Flow(
        name="m02-model-to-tool-schema",
        title="One model, two jobs: describe the tool, check the call",
        subtitle="This loop is exactly how tool use works in module 09.",
        col_w=230,
        row_h=125,
        nodes=[
            Node("model", "RefundArgs", 0, 0, "teal", sub="a BaseModel"),
            Node("schema", "JSON Schema", 1.5, 0, "teal", sub="model_json_schema()"),
            Node("claude", "Claude", 3, 0, "violet", sub="decides to call it"),
            Node("check", "model_validate()", 3, 1, "sky", sub="your code"),
            Node("obj", "RefundArgs object", 0, 1, "green", sub="typed and clean"),
        ],
        steps=[
            Pulse(
                "model", "You describe the tool's input ONCE, as a Pydantic model with constraints."
            ),
            Go(
                "model",
                "schema",
                "model_json_schema() turns the class into a JSON Schema dict.",
                label="schema",
            ),
            Go(
                "schema",
                "claude",
                "You send it as the tool's input_schema, so Claude knows the exact shape.",
                label="input_schema",
            ),
            Go(
                "claude",
                "check",
                "Claude replies with a tool_use block whose input SHOULD match.",
                label="tool_use.input",
                dashed=True,
            ),
            Go(
                "check",
                "obj",
                "The SAME model validates it. Valid: a typed object. Invalid: a ValidationError to report back.",
                label="valid",
            ),
        ],
    ),
]
