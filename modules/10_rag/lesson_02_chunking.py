"""Lesson 2 -- chunking: how you cut the documents decides what search can ever find.

    uv run python modules/10_rag/lesson_02_chunking.py

No model call in this lesson: chunking is plain string handling, and it is where most RAG
systems quietly go wrong.
"""

from rich.table import Table

# Lessons use the reference implementation, so they run even before you finish the exercises.
from solutions import build_chunks, chunk_paragraphs, chunk_text, load_corpus

from academy.runner import console, header, note, run, step

FACT = "Meals are reimbursed as a flat per diem of $65 per day. Alcohol is not covered."


def main() -> None:
    header("Lesson 2 - Chunking", "Search returns chunks, never whole documents.")
    docs = load_corpus()

    step("1. Fixed-size cuts ignore meaning: the number $65 is sliced in half")
    plain = chunk_text(FACT, size=45)
    for piece in plain:
        print(f"  |{piece}|")
    note(
        "One chunk ends '...per diem of $6', the next starts '5 per day...'. Neither answers anything."
    )

    step("2. Overlap: repeat the end of each chunk at the start of the next")
    overlapped = chunk_text(FACT, size=45, overlap=15)
    for piece in overlapped:
        print(f"  |{piece}|")
    note(
        f"Now a chunk holds '$65' whole. The price: {len(overlapped)} chunks instead of {len(plain)}, and duplicate hits."
    )

    step("3. Paragraph-aware chunking follows the author's structure instead")
    chunks = chunk_paragraphs(docs["travel_policy"], max_chars=450)
    for i, piece in enumerate(chunks):
        headings = [line for line in piece.splitlines() if line.startswith("#")]
        print(f"  travel_policy#{i}  {len(piece):>3} chars  headings inside: {headings}")
    note(
        "Cuts fall BETWEEN paragraphs, never inside a rule, and each heading travels with its text."
    )

    step("4. The size trade-off, measured on the whole handbook")
    table = Table("max_chars", "chunks", "avg chars", "what goes wrong")
    problems = {
        150: "too small: facts lose their context ('it' = what?)",
        450: "a good start for policy text",
        1500: "too big: one chunk mixes topics, the match score gets diluted",
    }
    for limit, problem in problems.items():
        pieces = build_chunks(docs, max_chars=limit)
        avg = sum(len(p.text) for p in pieces) // len(pieces)
        table.add_row(str(limit), str(len(pieces)), str(avg), problem)
    console.print(table)
    note(
        "There is no universal size. Pick one, then MEASURE retrieval on real questions (module 11)."
    )

    step("5. Ids make every answer traceable")
    for chunk in build_chunks(docs, max_chars=450)[:3]:
        print(f"  {chunk.id:<18} doc={chunk.doc_id}")
    note("'document#position' lets a citation point at a place a human can open and check.")


if __name__ == "__main__":
    run(main)
