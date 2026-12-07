"""Lesson 3 -- keyword search with BM25: a ranking formula you can do by hand.

    uv run python modules/10_rag/lesson_03_keyword_search.py

BM25 is what Elasticsearch, OpenSearch and Lucene use by default. It is fast, free, explainable,
and it fails in exactly one way: the question must share WORDS with the document.
"""

import math

# Lessons use the reference implementation, so they run even before you finish the exercises.
from solutions import BM25Index, build_chunks, load_corpus, tokenize

from academy import config
from academy.fakes import text_message
from academy.llm import text_of
from academy.runner import header, lesson_client, note, run, step

QUESTION = "How do I get my money back for a taxi?"

# What Claude would write when asked to rewrite the question in the handbook's vocabulary.
CANNED = [text_message("reimburse reimbursed taxi taxis rideshare airport transfer expenses")]


def show_hits(index: BM25Index, query: str) -> None:
    hits = index.search(query, k=3)
    if not hits:
        print("  (no results at all)")
    for h in hits:
        print(f"  {h.score:5.2f}  {h.chunk.id:<16} {h.chunk.text.splitlines()[0][:48]}")


def main() -> None:
    header(
        "Lesson 3 - BM25 keyword search", "Score = rare words x saturated counts x length penalty."
    )
    client = lesson_client(CANNED)
    chunks = build_chunks(load_corpus(), max_chars=450)
    index = BM25Index(chunks)

    step("1. Tokenize: lowercase, split on punctuation, drop stopwords")
    print("  ", tokenize("What is the hotel limit per night? ($220 in most cities)"))

    step("2. One score by hand: the word 'hotel' in the chunk about hotels")
    target = next(c for c in chunks if "hotel limit" in c.text)
    n_total = len(chunks)
    n_with = sum("hotel" in tokenize(c.text) for c in chunks)
    idf = math.log(1 + (n_total - n_with + 0.5) / (n_with + 0.5))
    tf = tokenize(target.text).count("hotel")
    dl = len(tokenize(target.text))
    avgdl = sum(len(tokenize(c.text)) for c in chunks) / n_total
    k1, b = 1.5, 0.75  # the usual defaults
    part = tf * (k1 + 1) / (tf + k1 * (1 - b + b * dl / avgdl))
    print(
        f"  chunks: {n_total}, containing 'hotel': {n_with}  ->  idf = ln(1 + (N-n+.5)/(n+.5)) = {idf:.2f}"
    )
    print(
        f"  in {target.id}: tf={tf}, length={dl} tokens (avg {avgdl:.0f})  ->  tf part = {part:.2f}"
    )
    print(f"  score('hotel') = idf x tf part = {idf * part:.2f}")
    note(
        "idf: a word in few chunks is a strong signal. The tf part saturates; long chunks are penalised."
    )

    step("3. A well-phrased question: top 3 chunks")
    show_hits(index, "What is the hotel limit per night?")
    note(
        "The right chunk wins by a mile: 'hotel', 'limit' and 'night' all appear in it; the runner-up has one."
    )

    step("4. The failure mode: the question uses different WORDS than the document")
    show_hits(index, QUESTION)
    note(
        "The handbook says 'reimbursed' and 'taxis'; you said 'money back' and 'taxi'. No shared word, no hit."
    )

    step("5. A common fix: let Claude rewrite the question in the corpus's vocabulary")
    prompt = f"Rewrite this question as a list of search keywords that an expense policy would use: {QUESTION}"
    reply = client.messages.create(
        model=config.MODEL, max_tokens=100, messages=[{"role": "user", "content": prompt}]
    )
    rewritten = text_of(reply)
    print("  rewritten:", rewritten)
    show_hits(index, rewritten)
    note("Other fixes: stemming ('taxis' -> 'taxi'), synonym lists, or embeddings (next lesson).")


if __name__ == "__main__":
    run(main)
