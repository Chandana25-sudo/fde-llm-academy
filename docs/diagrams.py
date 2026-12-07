"""Diagrams for the top-level docs and the landing page. Build: uv run python scripts/build_diagrams.py --only docs/"""

from academy.diagrams import Actor, Flow, Go, Msg, Node, Note, Pulse, Sequence

DIAGRAMS = [
    Flow(
        name="home-journey",
        title="The journey: from TypeScript developer to FDE",
        subtitle="Three phases of code, three capstone engagements, and the non-code half of the job.",
        col_w=215,
        row_h=120,
        nodes=[
            Node("py", "Phase 1 · Python", 0, 0, "sky", sub="modules 01-06"),
            Node("llm", "Phase 2 · LLM", 1, 0, "violet", sub="modules 07-11"),
            Node("ship", "Phase 3 · Ship", 2, 0, "teal", sub="modules 12-14"),
            Node("eng", "Engagements", 3, 0, "amber", sub="play the FDE"),
            Node("fde", "fde/ · the job itself", 3, 1, "rose", sub="discovery · comms · handoff"),
        ],
        steps=[
            Go("py", "llm", "Python first: the language, types, async, tests and messy data."),
            Go("llm", "ship", "Then the LLM core: API, prompting, tools and agents, RAG, evals."),
            Go(
                "ship", "eng", "Then production: cost, reliability, MCP, serving. Now you can ship."
            ),
            Go(
                "fde",
                "eng",
                "Alongside it all, fde/ teaches discovery, scoping and handoff.",
                label="the other half",
            ),
            Pulse("eng", "Three simulated customer projects tie everything together."),
        ],
    ),
    Flow(
        name="home-agent-loop",
        title="The agent loop in one picture",
        subtitle="Claude never runs your code. It asks; your code runs the tool; Claude reads the result.",
        col_w=230,
        row_h=120,
        nodes=[
            Node("claude", "Claude", 0, 0.5, "violet", sub="messages.create"),
            Node("app", "Your code", 1.5, 0.5, "sky", sub="the loop"),
            Node("tool", "Your tool", 3, 0.5, "amber", sub="get_order()"),
        ],
        steps=[
            Go(
                "app",
                "claude",
                "Your code sends the question plus a menu of tools Claude may ask for.",
                label="messages + tools",
            ),
            Pulse(
                "claude", "Claude decides it needs data, so it stops with stop_reason = tool_use."
            ),
            Go(
                "claude",
                "app",
                "The reply names a tool and its arguments. Claude has NOT run anything.",
                label="tool_use",
            ),
            Go(
                "app",
                "tool",
                "YOUR code runs the tool. This is where permissions and guardrails live.",
                label="run it",
            ),
            Go(
                "tool",
                "app",
                "The tool returns real data from the customer's system.",
                label="result",
                dashed=True,
            ),
            Go(
                "app",
                "claude",
                "You send the result back, and Claude writes the final answer.",
                label="tool_result",
            ),
        ],
    ),
    Sequence(
        name="home-tool-call",
        title="A tool call as a conversation",
        gap=250,
        actors=[
            Actor("u", "Customer", "teal"),
            Actor("app", "Your app", "sky"),
            Actor("c", "Claude", "violet"),
        ],
        steps=[
            Msg("u", "app", "Where is order 42?", "A customer asks a question."),
            Msg("app", "c", "create(tools=[...])", "Your app forwards it with the tool menu."),
            Msg("c", "app", "tool_use get_order(42)", "Claude asks for a tool call.", dashed=True),
            Note("app", "runs get_order(42)", "Your code executes it, not Claude."),
            Msg("app", "c", "tool_result: shipped", "The result goes back to Claude."),
            Msg(
                "c",
                "app",
                "It shipped yesterday.",
                "Claude answers in plain language.",
                dashed=True,
            ),
        ],
    ),
]
