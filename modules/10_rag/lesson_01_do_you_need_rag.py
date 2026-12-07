"""Lesson 1 -- do you even need RAG? (Often: no.)

    uv run python modules/10_rag/lesson_01_do_you_need_rag.py

Three questions, in order: what does Claude know about Acme's handbook? What if we paste the
WHOLE handbook into the prompt? And at what size does that stop working?
"""

from rich.table import Table

# Lessons use the reference implementation, so they run even before you finish the exercises.
from solutions import load_corpus

from academy import config
from academy.fakes import text_message
from academy.llm import text_of
from academy.runner import console, header, lesson_client, note, run, step

QUESTION = "What is the hotel limit per night when I travel for Acme?"

CANNED = [
    text_message(
        "I don't have access to Acme's internal travel policy, so I can't tell you its hotel "
        "limit. Please check the policy document or ask your manager."
    ),
    text_message(
        "The hotel limit is $220 per night. In Tier 1 cities (New York, San Francisco, London and "
        "Tokyo) it is $300 per night."
    ),
]

INPUT_PER_M = 4.0  # $ per million input tokens (Opus 5.5)
CACHE_READ = 0.1  # a round number; real cache-read prices vary by model (module 12)


def tokens(text: str) -> int:
    """Rough estimate: ~4 characters per token. (The real count: client.messages.count_tokens.)"""
    return len(text) // 4


def main() -> None:
    header(
        "Lesson 1 - Do you need RAG?",
        "Private data is the reason for RAG. Size is the reason to skip it.",
    )
    client = lesson_client(CANNED)
    docs = load_corpus()
    handbook = "\n\n".join(
        f'<document name="{name}">\n{text}\n</document>' for name, text in docs.items()
    )

    step("1. Ask Claude about private data it has never seen")
    reply = client.messages.create(
        model=config.MODEL, max_tokens=512, messages=[{"role": "user", "content": QUESTION}]
    )
    print("claude:", text_of(reply))
    note("Knowledge cutoff + private data: the model cannot know Acme's numbers. It should say so.")

    step(
        f"2. Paste the WHOLE handbook ({len(docs)} documents, ~{tokens(handbook):,} tokens) into the prompt"
    )
    reply = client.messages.create(
        model=config.MODEL,
        max_tokens=512,
        messages=[
            {"role": "user", "content": f"{handbook}\n\nUsing only the documents above: {QUESTION}"}
        ],
    )
    print("claude:", text_of(reply))
    note("No chunking, no index, no retrieval bugs. For a corpus this small, this IS the solution.")

    step("3. When does 'just paste it' stop working? (cost of ONE question, Opus 5.5 input price)")
    table = Table(
        "corpus",
        "tokens",
        "fits in 1M context?",
        "paste, no cache",
        "paste, cached",
        "RAG (3 chunks)",
    )
    rag_tokens = 1_500
    for label, size in [
        ("this handbook", tokens(handbook)),
        ("a team wiki", 50_000),
        ("a product manual set", 500_000),
        ("a whole company", 5_000_000),
    ]:
        fits = size <= 1_000_000
        plain = f"${size * INPUT_PER_M / 1e6:.4f}" if fits else "impossible"
        cached = f"${size * INPUT_PER_M * CACHE_READ / 1e6:.4f}" if fits else "impossible"
        table.add_row(
            label,
            f"{size:,}",
            "yes" if fits else "NO",
            plain,
            cached,
            f"${rag_tokens * INPUT_PER_M / 1e6:.4f}",
        )
    console.print(table)
    note(
        "Prompt caching (module 12) makes repeated pasting ~10x cheaper -- but it still has to fit,"
    )
    note(
        "and a long prompt is slower and can bury the one paragraph that matters. Beyond ~100k tokens, retrieve."
    )


if __name__ == "__main__":
    run(main)
