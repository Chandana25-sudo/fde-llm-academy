"""Lesson 1 -- your first Claude API call, and what comes back.

    uv run python modules/07_claude_api_basics/lesson_01_hello_claude.py

Read the output top to bottom. The goal is NOT to see "Paris" -- it is to see the SHAPE of a
response: a list of content blocks, a stop_reason, and a usage count.
"""

from academy import config
from academy.fakes import text_message
from academy.llm import text_of
from academy.runner import header, lesson_client, note, run, show, step

# What the model "says" in OFFLINE mode (hand-written, but shaped exactly like a real response).
CANNED = [text_message("Paris.", input_tokens=14, output_tokens=6)]


def main() -> None:
    header(
        "Lesson 1 - Hello, Claude", "One request, one response. Nothing is remembered afterwards."
    )
    client = lesson_client(CANNED)

    step("Make the call: a model, a token limit, and a list of messages")
    reply = client.messages.create(
        model=config.MODEL,
        max_tokens=1024,  # a CEILING on the reply length, not a target. Don't set it tiny.
        messages=[{"role": "user", "content": "What is the capital of France? One word."}],
    )

    step("The whole response object")
    show("Message", reply)
    note(
        "TS analogy: `reply` is a typed object, like the JSON you'd get from fetch() -- but parsed."
    )

    step("Pull out the three things you will use constantly")
    print("content blocks :", [block.type for block in reply.content])
    print("text           :", text_of(reply))
    print("stop_reason    :", reply.stop_reason)
    print("tokens in/out  :", reply.usage.input_tokens, "/", reply.usage.output_tokens)

    note(
        "`content` is a LIST. Never write reply.content[0].text -- with thinking on, block 0 is thinking."
    )
    note("`stop_reason` tells you WHY it stopped. 'end_turn' is the happy path; check the others.")


if __name__ == "__main__":
    run(main)
