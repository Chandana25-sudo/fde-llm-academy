"""Lesson 4 -- embeddings as an idea (with a toy you can read), and hybrid retrieval.

    uv run python modules/10_rag/lesson_04_embeddings_and_hybrid.py

An embedding turns text into a list of numbers so that "similar" texts get similar lists.
Real embedding models are LEARNED, so 'money back' lands near 'reimbursed'. Ours is a toy
(hashed bag-of-words): it shows the plumbing -- vectors, cosine, an index -- not the magic.
"""

import zlib
from collections import defaultdict

# Lessons use the reference implementation, so they run even before you finish the exercises.
from solutions import (
    BM25Index,
    VectorIndex,
    build_chunks,
    cosine,
    embed_hash,
    load_corpus,
    tokenize,
)

from academy.runner import header, note, run, step


def rrf(rankings: list[list[str]], k: int = 60) -> list[tuple[str, float]]:
    """Reciprocal rank fusion: score(doc) = sum over lists of 1 / (k + rank). Needs ranks only."""
    scores: dict[str, float] = defaultdict(float)
    for ranking in rankings:
        for rank, doc_id in enumerate(ranking, start=1):
            scores[doc_id] += 1 / (k + rank)
    return sorted(scores.items(), key=lambda item: -item[1])


def main() -> None:
    header(
        "Lesson 4 - Embeddings and hybrid search", "Vectors + cosine, then merging two rankings."
    )
    chunks = build_chunks(load_corpus(), max_chars=450)

    step("1. A hashed bag-of-words 'embedding': each word lights up one slot of a long vector")
    vec = embed_hash("hotel limit per night")
    lit = [(i, round(v, 2)) for i, v in enumerate(vec) if v]
    print(f"  length {len(vec)}, non-zero slots: {lit}")
    note("Three words -> three slots, each 1/sqrt(3) = 0.58 so the vector has length 1.")
    note(
        "We use zlib.crc32, not hash(): Python's hash() of a string changes every run (try it twice)."
    )

    step("2. Cosine similarity: do two vectors point the same way?")
    base = embed_hash("hotel limit per night")
    for other in ["night limit hotel", "hotel rates in big cities", "laptop refresh cycle"]:
        print(f"  cosine vs {other!r:<30} = {cosine(base, embed_hash(other)):.2f}")
    note(
        "Same words in any order = 1.0. 'rates' vs 'limit' = 0: the toy cannot see synonyms. A real model can."
    )

    step("3. Why 'hash' is a trick: with only 8 slots, different words collide")
    slots: dict[int, set[str]] = defaultdict(set)
    for chunk in chunks:
        for token in tokenize(chunk.text):
            slots[zlib.crc32(token.encode()) % 8].add(token)
    sample = sorted(slots[3])[:6]
    print(f"  slot 3 is shared by {len(slots[3])} different words, e.g. {sample}")
    note(
        "Collisions add noise; 1024 slots (our default) makes them rare. Real vectors have 768-3,072 learned dims."
    )

    step("4. Keyword vs vector search on the same questions")
    bm25, vectors = BM25Index(chunks), VectorIndex(chunks)
    for question in [
        "How many days of paid leave for a new parent?",
        "Who approves a trip over two thousand dollars?",
    ]:
        print(f"  Q: {question}")
        print("    bm25  :", [h.chunk.id for h in bm25.search(question, 3)])
        print("    vector:", [h.chunk.id for h in vectors.search(question, 3)])
    note(
        "Question 2: both miss it. The handbook writes '$2,000' (tokens '2' and '000'), you wrote words."
    )
    note("Normalising numbers is an INDEXING job. Rule of thumb: keywords win on codes and names,")
    note("vectors win on paraphrase, and hybrid search covers both.")

    step("5. Hybrid: merge the two rankings with reciprocal rank fusion (RRF)")
    print("  worked example: A = [x, y, z], B = [y, w, x]")
    for doc_id, score in rrf([["x", "y", "z"], ["y", "w", "x"]]):
        print(f"    {doc_id}: {score:.4f}")
    note(
        "y is 2nd + 1st, x is 1st + 3rd: both lists agree on them, so they win. RRF ignores raw scores."
    )
    question = "How many days of paid leave for a new parent?"
    merged = rrf(
        [
            [h.chunk.id for h in bm25.search(question, 5)],
            [h.chunk.id for h in vectors.search(question, 5)],
        ]
    )
    print("  hybrid top 3:", [doc_id for doc_id, _ in merged[:3]])
    note(
        "RRF needs only ranks, because BM25 scores (0-20) and cosines (0-1) cannot be added directly."
    )

    step("6. Reranking (concept)")
    note(
        "Production shape: hybrid fetches ~50 candidates cheaply, a RERANKER (a cross-encoder model, or"
    )
    note("Claude scoring each candidate) re-orders them, and only the top 3-5 reach the prompt.")
    note(
        "Hosted embedding and rerank models come from providers such as Voyage AI, Cohere or OpenAI."
    )
    note(
        "There is no Anthropic embeddings endpoint; anything that maps text -> vector fits VectorIndex."
    )


if __name__ == "__main__":
    run(main)
