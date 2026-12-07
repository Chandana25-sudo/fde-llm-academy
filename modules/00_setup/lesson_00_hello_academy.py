"""Lesson 0 -- prove your setup works, and see which mode your lessons will run in.

uv run python modules/00_setup/lesson_00_hello_academy.py
"""

from academy import config
from academy.fakes import text_message
from academy.llm import describe_mode, text_of
from academy.runner import header, is_live, lesson_client, note, run, step

CANNED = [text_message("Hello from the other side of the fake API!")]


def main() -> None:
    header("Lesson 0 - Hello, Academy", "If this prints a greeting, your toolchain is ready.")

    step("Which mode am I in?")
    print("mode :", describe_mode())
    print("model:", config.MODEL)
    print("live :", is_live())
    note("Offline is fine. Every exercise and test in this course works without an API key.")

    step("One call through the same code path every lesson uses")
    client = lesson_client(CANNED)
    reply = client.messages.create(
        model=config.MODEL,
        max_tokens=256,
        messages=[{"role": "user", "content": "Say hello."}],
    )
    print("reply:", text_of(reply))
    note("Next: run `uv run academy list` for the course map, then open modules/01 or 07.")


if __name__ == "__main__":
    run(main)
