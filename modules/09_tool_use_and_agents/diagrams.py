"""Animated diagrams for module 09. Build: uv run python scripts/build_diagrams.py --only 09_tool_use"""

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
    # ---------------------------------------------------------------- the flagship: the loop ----
    Flow(
        name="m09-agent-loop",
        title="The agent loop",
        subtitle="Claude only ASKS for tools. Your code runs them, and decides what is allowed.",
        col_w=235,
        row_h=125,
        nodes=[
            Node("claude", "Claude", 0, 0.5, "violet", sub="messages.create"),
            Node("app", "Your code", 1.5, 0.5, "sky", sub="the loop"),
            Node("tool", "Your tool", 3, 0.5, "amber", sub="get_order()"),
            Node("done", "Final answer", 1.5, 1.75, "green", shape="pill"),
        ],
        steps=[
            Go(
                "app",
                "claude",
                "Your code sends the question and the tool definitions to Claude.",
                label="messages",
            ),
            Pulse(
                "claude",
                "Claude reads the tool descriptions and decides: answer now, or ask for a tool?",
            ),
            Go(
                "claude",
                "app",
                "It stops with stop_reason = tool_use. It has only ASKED: nothing has run yet.",
                label="tool_use",
                dashed=True,
            ),
            Go(
                "app",
                "tool",
                "YOUR code checks the request and runs the real function.",
                label="run",
            ),
            Go(
                "tool",
                "app",
                "The tool returns data, or an error. Either way it goes back to Claude.",
                label="result",
                dashed=True,
            ),
            Go(
                "app",
                "claude",
                "The result goes back as a tool_result in a user message. Round again.",
                label="messages",
            ),
            Go(
                "claude",
                "app",
                "Enough information: stop_reason = end_turn, and the reply is plain text.",
                label="end_turn",
                dashed=True,
            ),
            Go(
                "app",
                "done",
                "The loop ends. Always cap the laps (max_steps) so a confused model cannot loop forever.",
                label="return",
            ),
        ],
    ),
    # ---------------------------------------------------------------- one call, on the wire ----
    Sequence(
        name="m09-one-tool-call",
        title="One tool call, on the wire",
        subtitle="Two API requests and one function call, with the ids that tie them together.",
        gap=300,
        actors=[
            Actor("api", "Claude API", "violet", sub="/v1/messages"),
            Actor("app", "Your code", "sky", sub="the loop"),
            Actor("tool", "get_order()", "amber", sub="your function"),
        ],
        steps=[
            Msg(
                "app",
                "api",
                "question + tools[get_order]",
                "Request 1: the user's question plus the definition of every tool Claude may use.",
            ),
            Note(
                "api",
                "chooses get_order",
                "Claude reads the tool descriptions and picks the tool that fits the job.",
            ),
            Msg(
                "api",
                "app",
                "tool_use id=toolu_01 A-1001",
                "The reply holds a tool_use block: an id, a tool name and JSON arguments.",
                dashed=True,
            ),
            Msg(
                "app",
                "tool",
                "get_order('A-1001')",
                "Your code runs the function. Claude never touches your systems.",
            ),
            Msg(
                "tool",
                "app",
                "{status: shipped}",
                "The function returns its result (or raises: that becomes an error result).",
                dashed=True,
            ),
            Msg(
                "app",
                "api",
                "tool_result id=toolu_01",
                "Request 2 repeats the history and adds the result, tagged with the SAME id.",
            ),
            Msg(
                "api",
                "app",
                "end_turn: 'It shipped'",
                "Claude reads the result and writes the final answer. No more tool_use.",
                dashed=True,
            ),
        ],
    ),
    # ---------------------------------------------------------------------- parallel calls ----
    Flow(
        name="m09-parallel-calls",
        title="Parallel tool calls",
        subtitle="Independent calls arrive together, run together, and are answered together.",
        col_w=235,
        row_h=170,
        nodes=[
            Node("claude", "Claude", 0, 0.5, "violet"),
            Node("app", "Your code", 1.5, 0.5, "sky"),
            Node("a", "get_order", 3, 0, "amber", sub="A-1001"),
            Node("b", "get_customer", 3, 1, "amber", sub="C-77"),
        ],
        steps=[
            Pulse(
                "claude",
                "When two lookups do not depend on each other, Claude may ask for both at once.",
            ),
            Go(
                "claude",
                "app",
                "ONE reply carrying TWO tool_use blocks, each with its own id.",
                label="2 x tool_use",
                dashed=True,
            ),
            Go("app", "a", "Run the first call...", label="run"),
            Go(
                "app",
                "b",
                "...and the second. Independent reads can run at the same time.",
                label="run",
            ),
            Go("a", "app", "Each tool answers on its own schedule.", label="result A", dashed=True),
            Go(
                "b",
                "app",
                "Collect every result, in the same order as the tool_use blocks.",
                label="result B",
                dashed=True,
            ),
            Go(
                "app",
                "claude",
                "ALL the tool_result blocks go back together, in ONE user message.",
                label="1 message",
            ),
        ],
    ),
    Chips(
        name="m09-one-message-all-results",
        title="Answer every tool_use in ONE user message",
        subtitle="The shape of the messages matters, not just their content.",
        rows=[
            Row(
                "assistant",
                [
                    Chip("text: 'Checking both.'", "violet"),
                    Chip("tool_use id=t1 get_order", "violet"),
                    Chip("tool_use id=t2 get_customer", "violet"),
                ],
                "One assistant turn: some text and two tool_use blocks. Each has its own id.",
            ),
            Row(
                "user  (right)",
                [Chip("tool_result id=t1", "green"), Chip("tool_result id=t2", "green")],
                "Right: ONE user message with a tool_result for EVERY id. Put results first, any text after.",
            ),
            Row(
                "user  (wrong)",
                [Chip("msg 1: tool_result t1", "rose"), Chip("msg 2: tool_result t2", "rose")],
                "Wrong: one message per result. It works against the grain, and Claude stops using parallel calls.",
            ),
            Row(
                "user  (worst)",
                [Chip("tool_result id=t1  (t2 missing)", "rose")],
                "Worst: an id left unanswered is rejected by the API with a 400 error.",
            ),
        ],
    ),
    # ------------------------------------------------------------------- tool definitions ----
    Flow(
        name="m09-schema-from-model",
        title="One Pydantic model, both directions",
        subtitle="The same class describes the tool to Claude AND validates what Claude sends back.",
        col_w=235,
        row_h=120,
        nodes=[
            Node("model", "Pydantic model", 0, 0.5, "teal", sub="class OrderArgs"),
            Node("schema", "Tool definition", 1.5, 0.5, "amber", sub="name + description + schema"),
            Node("claude", "Claude", 3, 0.5, "violet"),
            Node("check", "validate_args", 1.5, 1.75, "sky", sub="model_validate"),
        ],
        steps=[
            Pulse(
                "model",
                "You write one model per tool. Field descriptions are documentation Claude reads.",
            ),
            Go(
                "model",
                "schema",
                "model_json_schema() turns the class into the schema Claude expects.",
                label="schema",
            ),
            Go(
                "schema",
                "claude",
                "The definitions travel in tools=[...] on every request.",
                label="tools",
            ),
            Go(
                "claude",
                "check",
                "Claude's arguments are JSON written by a model: untrusted input, like a form post.",
                label="tool_use.input",
                dashed=True,
            ),
            Go(
                "check",
                "model",
                "model_validate() checks types and rules. Invalid? Say exactly what is wrong.",
                label="validate",
            ),
            Pulse(
                "check",
                "Valid: run the tool. Invalid: return is_error so Claude can fix the call itself.",
            ),
        ],
    ),
    # ------------------------------------------------------------------------- guardrails ----
    Stack(
        name="m09-guardrails",
        title="Guardrails: safe by default, layer by layer",
        subtitle="Each layer catches what the one below missed. All of them live in YOUR code.",
        layers=[
            Layer(
                "Audit log",
                "every call, its arguments and the decision",
                "slate",
                "Top: log every call, its arguments and who approved it. You will need it the first time something goes wrong.",
            ),
            Layer(
                "Step and cost budget",
                "max_steps, timeouts, token limits",
                "amber",
                "Cap the laps, the time and the tokens, so a confused model cannot run up the bill.",
            ),
            Layer(
                "Idempotent writes",
                "repeating a write does nothing new",
                "teal",
                "Make writes safe to repeat: networks retry and models repeat themselves.",
            ),
            Layer(
                "Human approval for writes",
                "ApprovalGate, fail closed",
                "rose",
                "Anything that changes the world waits for a human. No answer means no.",
            ),
            Layer(
                "Argument validation",
                "Pydantic on every call",
                "sky",
                "Validate every argument like untrusted input, and return clear errors.",
            ),
            Layer(
                "Allowlist of tools",
                "only registered tools can run",
                "violet",
                "Only tools you registered can run. Unknown names become an error result.",
            ),
            Layer(
                "Read-only by default",
                "start with tools that cannot change anything",
                "green",
                "Foundation: begin with read-only tools. Add a write tool only when you must.",
            ),
        ],
    ),
    # --------------------------------------------------------------------- approval gate ----
    Sequence(
        name="m09-approval-gate",
        title="A human-in-the-loop approval gate",
        subtitle="Reads flow freely. Writes stop and ask.",
        gap=330,
        actors=[
            Actor("claude", "Claude", "violet"),
            Actor("app", "Your loop", "sky", sub="ApprovalGate"),
            Actor("human", "A human", "green", sub="Slack / CLI / ticket"),
        ],
        steps=[
            Msg(
                "claude",
                "app",
                "tool_use: issue_refund $49",
                "Claude asks to refund an order. That is a WRITE tool: it changes the world.",
            ),
            Note(
                "app",
                "allowlist + validate args",
                "Your loop checks the tool exists and the arguments are valid, before bothering anyone.",
            ),
            Msg(
                "app",
                "human",
                "Allow refund $49 on A-1001?",
                "The gate pauses the loop and asks a person, showing the exact arguments.",
            ),
            Msg(
                "human",
                "app",
                "approved",
                "A clear YES is the only thing that lets the call through.",
                dashed=True,
            ),
            Note(
                "app",
                "run issue_refund()  (idempotent)",
                "Only now does the function run. Idempotent, in case the call is retried.",
            ),
            Msg(
                "app",
                "claude",
                "tool_result: refund created",
                "The result goes back to Claude. On a NO, it gets an is_error 'Denied' result instead.",
            ),
            Note(
                "app",
                "no / timeout / error = NO",
                "Fail closed: if the approval system itself breaks, the answer is no.",
                color="rose",
            ),
        ],
    ),
]
