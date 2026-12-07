"""Animated diagrams for module 07. Build with: uv run python scripts/build_diagrams.py --only 07"""

from academy.diagrams import Actor, Chip, Chips, Flow, Go, Msg, Node, Note, Pulse, Row, Sequence

DIAGRAMS = [
    Sequence(
        name="m07-one-api-call",
        title="One API call, end to end",
        subtitle="The API is plain request/response. It remembers nothing between calls.",
        gap=330,
        actors=[
            Actor("app", "Your code", "sky", sub="python"),
            Actor("api", "Claude API", "violet", sub="/v1/messages"),
        ],
        steps=[
            Msg(
                "app",
                "api",
                "POST model + max_tokens + messages",
                "Your code sends ONE request: a model, a token limit and the list of messages.",
            ),
            Note(
                "api",
                "reads every message you sent",
                "Claude reads the whole list from the top. It has no memory of earlier calls.",
            ),
            Note("api", "thinks, then writes", "Claude generates the reply, token by token."),
            Msg(
                "api",
                "app",
                "200 content[] + stop_reason + usage",
                "You get back a LIST of content blocks, why it stopped, and a token count.",
                dashed=True,
            ),
            Note(
                "app",
                "check stop_reason, read blocks",
                "Your job: look at stop_reason first, then read the blocks you care about.",
            ),
        ],
    ),
    Chips(
        name="m07-history-grows",
        title="Multi-turn chat = you resend the history",
        subtitle="The API is stateless. 'Memory' is just you sending the whole list again.",
        rows=[
            Row("call 1", [Chip("user: I'm Priya", "sky")], "Call 1 sends a single message."),
            Row(
                "call 2",
                [
                    Chip("user: I'm Priya", "sky"),
                    Chip("asst: Hi Priya!", "violet"),
                    Chip("user: my name?", "sky"),
                ],
                "Call 2 re-sends EVERYTHING, plus the new question. That is how Claude 'remembers'.",
            ),
            Row(
                "call 3",
                [
                    Chip("user: I'm Priya", "sky"),
                    Chip("asst: Hi Priya!", "violet"),
                    Chip("user: my name?", "sky"),
                    Chip("asst: Priya.", "violet"),
                    Chip("user: thanks", "sky"),
                ],
                "The list only grows. YOU store it, so you also pay to re-send it every time.",
            ),
        ],
    ),
    Chips(
        name="m07-streaming-events",
        title="Streaming: the reply arrives in pieces",
        subtitle="Same answer, but the first words show up immediately.",
        rows=[
            Row(
                "on the wire",
                [
                    Chip("message_start", "slate"),
                    Chip("content_block_start", "slate"),
                    Chip("text_delta 'Par'", "teal"),
                    Chip("text_delta 'is.'", "teal"),
                    Chip("content_block_stop", "slate"),
                    Chip("message_delta", "amber"),
                    Chip("message_stop", "slate"),
                ],
                "Under the hood the API sends a stream of small events (Server-Sent Events).",
            ),
            Row(
                "your loop",
                [Chip("'Par'", "teal"), Chip("'is.'", "teal")],
                "stream.text_stream hands you just the text pieces; print them as they arrive.",
            ),
            Row(
                "at the end",
                [Chip("stop_reason: end_turn", "amber"), Chip("usage: 14 in / 6 out", "amber")],
                "get_final_message() gives the complete Message once the stream closes.",
            ),
        ],
    ),
    Flow(
        name="m07-error-routing",
        title="What the SDK retries, and what you must handle",
        subtitle="You do NOT write your own retry loop around messages.create.",
        col_w=230,
        row_h=125,
        nodes=[
            Node("call", "messages.create()", 0, 0.5, "sky"),
            Node("sdk", "SDK retry layer", 1.5, 0.5, "violet", sub="max_retries=2"),
            Node("ok", "Message", 3, 0, "green"),
            Node("you", "Your except block", 3, 1, "rose", sub="typed errors"),
        ],
        steps=[
            Go("call", "sdk", "Your call goes through the SDK first."),
            Go(
                "sdk",
                "ok",
                "Success, or a transient failure (429 / 5xx / network) that the SDK retried for you.",
                label="2xx",
            ),
            Go(
                "sdk",
                "you",
                "Not retryable (400 / 401 / 403 / 404), or still failing after retries: it reaches YOU.",
                label="raise",
                dashed=True,
            ),
            Pulse(
                "you",
                "Catch the specific class: RateLimitError, AuthenticationError, BadRequestError...",
            ),
        ],
    ),
]
