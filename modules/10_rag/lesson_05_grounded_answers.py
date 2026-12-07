"""Lesson 5 -- grounded answers: sources in, citations out, and a way to say "I don't know".

    uv run python modules/10_rag/lesson_05_grounded_answers.py

The full loop with the reference implementation, then Claude's built-in citations feature.
"""

from anthropic.types import CitationCharLocation, Message, TextBlock, Usage

# Lessons use the reference implementation, so they run even before you finish the exercises.
from solutions import (
    NO_ANSWER,
    SYSTEM_PROMPT,
    BM25Index,
    answer_with_citations,
    build_chunks,
    build_context,
    load_corpus,
)

from academy import config
from academy.fakes import text_message
from academy.runner import header, lesson_client, note, run, show, step

DOCS = load_corpus()
SENTENCE = "The hotel limit is $220 per night."
START = DOCS["travel_policy"].index(SENTENCE)

CANNED = [
    text_message(
        "The hotel limit is $220 per night [S1]. In Tier 1 cities it is $300 per night [S1]."
    ),
    text_message(NO_ANSWER),  # step 4: the model sees weak sources and declines
    text_message(
        "Employees receive 20 days of paid time off per year [S1][S4]."
    ),  # step 5: [S4] is invented
    Message(  # step 6: the shape of a reply that uses Claude's built-in citations
        id="msg_fake_cite",
        type="message",
        role="assistant",
        model=config.MODEL,
        content=[
            TextBlock(type="text", text="Hotels are capped at ", citations=None),
            TextBlock(
                type="text",
                text="$220 per night",
                citations=[
                    CitationCharLocation(
                        type="char_location",
                        cited_text=SENTENCE,
                        document_index=0,
                        document_title="travel_policy",
                        start_char_index=START,
                        end_char_index=START + len(SENTENCE),
                        file_id=None,
                    )
                ],
            ),
            TextBlock(type="text", text=".", citations=None),
        ],
        stop_reason="end_turn",
        stop_sequence=None,
        usage=Usage(input_tokens=900, output_tokens=20),
    ),
]


def main() -> None:
    header(
        "Lesson 5 - Grounded answers", "Retrieve -> assemble -> generate -> check the citations."
    )
    client = lesson_client(CANNED)
    chunks = build_chunks(DOCS, max_chars=450)
    index = BM25Index(chunks)
    by_id = {c.id: c for c in chunks}

    step(
        "1. What the model is shown: rules in the system prompt, numbered sources in the user turn"
    )
    question = "What is the hotel limit per night?"
    hits = index.search(question, k=2)
    print(SYSTEM_PROMPT, "\n")
    print(build_context([h.chunk for h in hits])[:420], "...")
    note(
        "Numbered <source> tags + 'cite as [S1]' + an exact refusal sentence = a prompt you can parse and test."
    )

    step("2. Ask, then follow every citation back to the text that supports it")
    answer = answer_with_citations(client, question, index, k=2)
    show("answer", answer)
    for chunk_id in answer.cited_ids:
        print(f"  [{chunk_id}] {by_id[chunk_id].text.splitlines()[-1][:90]}...")
    note("A citation is only worth something if a human (or a test) can check it. Log cited_ids.")

    step("3. No evidence at all: refuse locally, without calling the model")
    answer = answer_with_citations(client, "What is the stock option vesting schedule?", index)
    print(f"  refused={answer.refused}  text={answer.text!r}")
    note(
        "BM25 found no chunk sharing a word with the question, so there was nothing to ground an answer on."
    )

    step("4. Weak evidence: the words match ('policy') but the topic does not")
    weak = index.search("What is the parking policy?", k=3)
    print("  best scores:", [round(h.score, 2) for h in weak], "(the hotel question scored 11+)")
    answer = answer_with_citations(client, "What is the parking policy?", index)
    print(f"  no threshold -> the model was asked, and declined itself: refused={answer.refused}")
    answer = answer_with_citations(client, "What is the parking policy?", index, min_score=3.0)
    print(f"  min_score=3  -> refused before asking:                    refused={answer.refused}")
    note(
        "Two layers: a score threshold (cheap) and the prompt's refusal rule (smart). BM25 scores are"
    )
    note(
        "relative to YOUR corpus, so tune the threshold on real questions -- that is what evals are for."
    )

    step("5. Verify the citations: a model can cite a source you never sent")
    answer = answer_with_citations(
        client, "How many days of paid time off do new employees get?", index
    )
    print(f"  cited_ids={answer.cited_ids}  bad_citations={answer.bad_citations}")
    note(
        "[S4] does not exist: fewer than 4 sources were sent. Treat bad_citations as a failed answer, and count them."
    )

    step("6. Claude's built-in citations: pass documents, get structured citations back")
    docs = [
        {
            "type": "document",
            "source": {"type": "text", "media_type": "text/plain", "data": DOCS[name]},
            "title": name,
            "citations": {"enabled": True},
        }
        for name in ("travel_policy", "expense_policy")
    ]
    reply = client.messages.create(
        model=config.MODEL,
        max_tokens=512,
        messages=[{"role": "user", "content": [*docs, {"type": "text", "text": question}]}],
    )
    for block in reply.content:
        if block.type == "text":
            for cite in block.citations or []:
                print(
                    f"  {block.text!r} <- {cite.document_title}[{cite.start_char_index}:{cite.end_char_index}]"
                )
                print(f"     quoted: {cite.cited_text!r}")
    note(
        "The API finds the supporting passage for you (char offsets into YOUR document). You still own"
    )
    note(
        "retrieval: whole documents go into the prompt, so this suits small sets or pre-retrieved docs."
    )


if __name__ == "__main__":
    run(main)
