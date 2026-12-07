"""Lesson 2 -- system prompts and "memory" (which is really just you re-sending the list).

uv run python modules/07_claude_api_basics/lesson_02_conversation.py
"""

from academy import config
from academy.fakes import text_message
from academy.llm import text_of
from academy.runner import header, lesson_client, note, run, show, step

CANNED = [
    text_message("Hi Priya! How can I help?"),
    text_message("Your name is Priya."),
    text_message("You're welcome, Priya!"),
]

SYSTEM = "You are a friendly support agent for Acme. Keep answers to one sentence."


def main() -> None:
    header("Lesson 2 - Multi-turn conversation", "The API is stateless. YOU keep the history.")
    client = lesson_client(CANNED)

    history: list[dict] = []

    def say(text: str) -> str:
        history.append({"role": "user", "content": text})
        reply = client.messages.create(
            model=config.MODEL,
            max_tokens=1024,
            system=SYSTEM,  # the system prompt is NOT part of `messages`; send it every call
            messages=history,
        )
        answer = text_of(reply)
        history.append({"role": "assistant", "content": answer})
        return answer

    step("Turn 1")
    print("user  : I'm Priya.")
    print("claude:", say("I'm Priya."))

    step("Turn 2 -- the proof that history matters")
    print("user  : What's my name?")
    print("claude:", say("What's my name?"))
    note("Claude only 'knows' the name because turn 1 is inside the list we just re-sent.")

    step("Turn 3")
    print("user  : Thanks!")
    print("claude:", say("Thanks!"))

    step("What we are now carrying around (and paying to re-send every call)")
    show("history", history)
    note(
        "Real apps trim or summarise old turns, or use prompt caching (module 12) to make this cheap."
    )


if __name__ == "__main__":
    run(main)
