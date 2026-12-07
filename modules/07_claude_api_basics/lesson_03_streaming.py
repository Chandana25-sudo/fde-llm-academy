"""Lesson 3 -- streaming: show the first words immediately instead of waiting for all of them.

uv run python modules/07_claude_api_basics/lesson_03_streaming.py
"""

from academy import config
from academy.fakes import text_message
from academy.runner import console, header, lesson_client, note, run, show, step

CANNED = [
    text_message(
        "A forward deployed engineer sits with the customer, builds the thing that works in their "
        "world, and brings what they learn back to the product team.",
        input_tokens=18,
        output_tokens=34,
    )
]


def main() -> None:
    header("Lesson 3 - Streaming", "Same answer, delivered in pieces as it is generated.")
    client = lesson_client(CANNED)

    step("Open a stream (it is a context manager, like `with open(...)`)")
    with client.messages.stream(
        model=config.MODEL,
        max_tokens=1024,
        messages=[
            {
                "role": "user",
                "content": "In one sentence: what does a forward deployed engineer do?",
            }
        ],
    ) as stream:
        console.print("[bold]claude:[/] ", end="")
        for piece in stream.text_stream:  # only the text pieces; raw events are available too
            console.print(piece, end="")
        console.print()
        final = stream.get_final_message()  # the complete Message, once the stream has closed

    step("After the stream: the same Message object you get from create()")
    show("stop_reason / usage", {"stop_reason": final.stop_reason, "usage": final.usage})

    note("Why stream? Users see words after ~1 second instead of staring at a spinner for 20.")
    note("It also avoids HTTP timeouts on long outputs. For big max_tokens, ALWAYS stream.")


if __name__ == "__main__":
    run(main)
