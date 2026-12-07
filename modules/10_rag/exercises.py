"""Module 10 -- YOUR exercises. Implement each function, then run:

    uv run academy test 10       # stops at the first failure, with a readable message

Work top to bottom: later exercises reuse earlier ones. Stuck? Read the hint under the function,
re-read the matching section of README.md, and only then peek at solutions.py.

The shape of the module: exercises 1-6 build a small SEARCH ENGINE (chunk, keyword search,
toy embeddings). Exercises 7-8 wrap it in a PROMPT that makes Claude answer from the results and
cite them. Everything is plain Python except the one model call in exercise 8, which takes the
``client`` as its first argument (the tests hand in a fake).
"""

from __future__ import annotations

import math  # noqa: F401  (exercises 4 and 5)
import re  # noqa: F401  (exercises 1, 3 and 7)
import zlib  # noqa: F401  (exercise 5)
from collections import Counter  # noqa: F401  (exercise 4)
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from academy.config import MODEL
from academy.llm import text_of  # noqa: F401  (exercise 8: joins the text blocks of a reply)

DATA_DIR = Path(__file__).resolve().parent / "data" / "acme_handbook"

# Words that carry no meaning for search. (Given.)
_STOPWORD_LIST = (
    "a an and are as at be but by can do does for from get has have how i if in is it many me much "
    "my of on or per s so t that the their there this to was what when where which who will with "
    "you your"
)
STOPWORDS = frozenset(_STOPWORD_LIST.split())

NO_ANSWER = "I can't answer that from the provided sources."

SYSTEM_PROMPT = f"""\
You answer questions about Acme's internal policies using ONLY the sources provided.
Rules:
1. End every factual statement with a citation such as [S1], using the ids of the sources you used.
2. If the sources do not contain the answer, reply with exactly: {NO_ANSWER}
3. Never use outside knowledge and never guess. Quote numbers exactly as written in the sources."""


# --- Given: small data classes and helpers. No work needed here. -------------------------------
@dataclass(frozen=True)
class Chunk:
    """One searchable passage. ``id`` looks like ``"travel_policy#2"`` (document#position)."""

    id: str
    doc_id: str
    text: str


@dataclass(frozen=True)
class Hit:
    """A search result: the chunk and how well it matched (higher is better)."""

    chunk: Chunk
    score: float


@dataclass(frozen=True)
class Answer:
    """What ``answer_with_citations`` returns."""

    text: str
    cited_ids: tuple[str, ...]  # chunk ids the answer cites (real ones only), in order of first use
    retrieved_ids: tuple[str, ...]  # chunk ids that were put in the prompt, in S1, S2... order
    refused: bool
    bad_citations: tuple[str, ...] = ()  # labels like "S9" that point at no source we sent


class Searchable(Protocol):
    """Anything with ``search(query, k)`` -- BM25Index and VectorIndex both fit."""

    def search(self, query: str, k: int = 3) -> list[Hit]: ...


def load_corpus(directory: Path | None = None) -> dict[str, str]:
    """Read every ``*.md`` file in the handbook folder -> ``{doc_id: text}`` (given)."""
    folder = directory or DATA_DIR
    return {path.stem: path.read_text() for path in sorted(folder.glob("*.md"))}


# --------------------------------------------------------------------------- exercise 1 ----
def tokenize(text: str) -> list[str]:
    """Turn text into the list of words a search engine will compare.

    1. lowercase everything
    2. keep runs of letters and digits only: ``re.findall(r"[a-z0-9]+", ...)`` (so ``"$220/night"``
       becomes ``["220", "night"]``)
    3. drop every word that is in ``STOPWORDS``

    No stemming: ``"expenses"`` and ``"expense"`` stay different words. (That is a real weakness
    of keyword search -- you will see it in lesson 2.) Return ``[]`` when nothing is left.
    """
    raise NotImplementedError("exercise 1: tokenize")


# --------------------------------------------------------------------------- exercise 2 ----
def chunk_text(text: str, size: int, overlap: int = 0) -> list[str]:
    """Cut ``text`` into windows of ``size`` characters; each starts ``size - overlap`` after the last.

        chunk_text("abcdefghij", 4)     -> ["abcd", "efgh", "ij"]
        chunk_text("abcdefghij", 4, 2)  -> ["abcd", "cdef", "efgh", "ghij"]

    Overlap exists so a fact that straddles a cut still appears whole in one of the windows.

    Rules:
      * ``size <= 0``, ``overlap < 0`` or ``overlap >= size`` -> ``ValueError`` (``overlap >= size``
        would loop forever or never advance).
      * empty text -> ``[]``; text shorter than ``size`` -> one chunk.
      * stop as soon as a window reaches the END of the text. Otherwise you emit a useless last
        window that is entirely contained in the previous one:
        ``chunk_text("abcd", 4, 1) == ["abcd"]``.

    Hint: a ``while start < len(text)`` loop; slice with ``text[start:start + size]``.
    """
    raise NotImplementedError("exercise 2: chunk_text")


# --------------------------------------------------------------------------- exercise 3 ----
def chunk_paragraphs(text: str, max_chars: int = 500) -> list[str]:
    """Structure-aware chunking: pack whole paragraphs into chunks of at most ``max_chars``.

    Steps:
      1. Paragraphs are separated by blank lines: ``re.split(r"\\n\\s*\\n", text)``. Strip each one
         and drop the empty ones.
      2. A *heading* is a paragraph that starts with ``#`` and is a single line. Glue every heading
         to the paragraph after it with ``"\\n"``, so a chunk never ENDS on a heading whose text
         landed in the next chunk. (A heading at the very end of the text stays alone.)
      3. Pack those units greedily, in order: add the next unit to the current chunk (joined with
         ``"\\n\\n"``) unless that would make the chunk longer than ``max_chars`` -- then start a
         new chunk.
      4. NEVER split inside a paragraph. A single unit longer than ``max_chars`` becomes its own
         (oversized) chunk; ``chunk_text`` is the tool for cutting inside text.

    Empty or whitespace-only text -> ``[]``.
    """
    raise NotImplementedError("exercise 3: chunk_paragraphs")


def build_chunks(docs: dict[str, str], max_chars: int = 500) -> list[Chunk]:
    """Chunk every document and give each piece a stable id (given; it calls YOUR chunker)."""
    return [
        Chunk(id=f"{doc_id}#{i}", doc_id=doc_id, text=piece)
        for doc_id, text in docs.items()
        for i, piece in enumerate(chunk_paragraphs(text, max_chars))
    ]


# --------------------------------------------------------------------------- exercise 4 ----
class BM25Index:
    """Okapi BM25 keyword search, from scratch (no libraries).

    For a query term ``t`` and a chunk ``d`` with ``f`` occurrences of ``t`` and ``dl`` tokens:

        idf(t)      = ln(1 + (N - n_t + 0.5) / (n_t + 0.5))      N = number of chunks,
                                                                  n_t = chunks containing t
        score(t, d) = idf(t) * f * (k1 + 1) / (f + k1 * (1 - b + b * dl / avgdl))

    The score of a chunk is the SUM over the distinct terms of the query. ``avgdl`` is the average
    chunk length in tokens. Use ``tokenize`` for the chunks and for the query. Defaults k1=1.5, b=0.75.

    Intuition for each part: ``idf`` makes rare words count more; the ``f`` fraction saturates, so
    10 mentions are not worth 10x one mention; ``dl / avgdl`` penalises long chunks.

    ``search(query, k)`` returns at most ``k`` ``Hit`` objects, best first, and NEVER a chunk
    whose score is 0 (no query word in it). Ties keep the corpus order (``list.sort`` is stable).
    A query word repeated twice counts once. Searching an empty index returns ``[]``.

    Hint: build the per-chunk ``Counter`` of tokens and the document frequencies in ``__init__``,
    not on every search.
    """

    def __init__(self, chunks: Iterable[Chunk], k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks = list(chunks)
        self.k1 = k1
        self.b = b
        # TODO: precompute whatever BM25 needs (token counts, lengths, avgdl, idf per term).

    def search(self, query: str, k: int = 3) -> list[Hit]:
        raise NotImplementedError("exercise 4: BM25Index.search")


# --------------------------------------------------------------------------- exercise 5 ----
def embed_hash(text: str, dim: int = 1024) -> list[float]:
    """A TOY embedding: hashed bag-of-words. Real embeddings are learned; the plumbing is the same.

    1. make a vector of ``dim`` zeros
    2. for every token of ``tokenize(text)``, add 1.0 to bucket ``zlib.crc32(token.encode()) % dim``
    3. L2-normalise (divide by the vector's length) so every vector has length 1. If the vector is
       all zeros (no tokens), return it unchanged.

    Use ``zlib.crc32``, NOT the built-in ``hash()``: ``hash("hotel")`` is different in every
    Python process (hash randomisation), so vectors you stored yesterday would not match today's.

    Word order does not matter ("night hotel" == "hotel night"), and two words that hash to the
    same bucket collide -- that is the price of the trick, and why ``dim`` is large.
    """
    raise NotImplementedError("exercise 5: embed_hash")


def cosine(a: list[float], b: list[float]) -> float:
    """Cosine similarity: ``dot(a, b) / (|a| * |b|)``.

    1.0 means "same direction", 0.0 "nothing in common", -1.0 "opposite". Scaling a vector does
    not change it. If either vector has length 0, return 0.0 (do not divide by zero).
    Different lengths -> ``ValueError`` mentioning "dimension" (the classic bug when you swap
    embedding models and forget to re-index).
    """
    raise NotImplementedError("exercise 5: cosine")


# --------------------------------------------------------------------------- exercise 6 ----
class VectorIndex:
    """Nearest-neighbour search over ``embed_hash`` vectors (brute force is fine up to ~100k chunks).

    ``__init__`` embeds every chunk once (``embed_hash(chunk.text, dim)``). ``search(query, k)``
    embeds the query the SAME way, scores every chunk with ``cosine``, drops scores <= 0, sorts
    best first and returns at most ``k`` ``Hit`` objects. Empty index -> ``[]``.
    """

    def __init__(self, chunks: Iterable[Chunk], dim: int = 1024) -> None:
        self.chunks = list(chunks)
        self.dim = dim
        # TODO: embed every chunk once.

    def search(self, query: str, k: int = 3) -> list[Hit]:
        raise NotImplementedError("exercise 6: VectorIndex.search")


# --------------------------------------------------------------------------- exercise 7 ----
def build_context(chunks: list[Chunk]) -> str:
    """Format retrieved chunks as numbered ``<source>`` blocks the model can cite.

    For the i-th chunk (counting from 1) write EXACTLY:

        <source id="S{i}" doc="{chunk.doc_id}">
        {chunk.text}
        </source>

    and join the blocks with a blank line (``"\\n\\n"``). No chunks -> empty string ``""``.

    Why ``S1``/``S2`` and not the chunk id? They are short, the model copies them reliably, and the
    prompt never exposes your internal ids. ``answer_with_citations`` maps labels back to ids.
    """
    raise NotImplementedError("exercise 7: build_context")


def parse_citations(text: str) -> list[str]:
    """Find the ``[S1]``-style citations in a model answer.

    Return the labels (``"S1"``, ``"S3"`` -- without brackets), each ONCE, in order of first
    appearance. Accept a single label ``[S1]`` and a comma list ``[S1, S3]``; stacked brackets
    ``[S1][S2]`` are simply two citations. Ignore anything else in brackets: ``[1]``, ``[note]``,
    ``[Source 1]``, ``(S1)``, ``[s1]``.

    Hint: ``re.findall(r"\\[(S\\d+(?:\\s*,\\s*S\\d+)*)\\]", text)`` finds the bracket contents; then split
    each on commas.
    """
    raise NotImplementedError("exercise 7: parse_citations")


# --------------------------------------------------------------------------- exercise 8 ----
def answer_with_citations(
    client: Any,
    question: str,
    index: Searchable,
    *,
    k: int = 3,
    min_score: float = 0.0,
    model: str = MODEL,
    max_tokens: int = 1024,
) -> Answer:
    """The whole RAG loop: retrieve -> assemble -> generate -> parse citations -> maybe refuse.

    1. ``hits = index.search(question, k)``; keep only hits with ``score > min_score``.
    2. NO hits -> return ``Answer(text=NO_ANSWER, cited_ids=(), retrieved_ids=(), refused=True)``
       WITHOUT calling the model. (Free, instant, and the model cannot make something up.)
    3. Otherwise call ``client.messages.create(model=..., max_tokens=..., system=SYSTEM_PROMPT,
       messages=[{"role": "user", "content": user}])`` where ``user`` is

           <sources>
           {build_context(the retrieved chunks)}
           </sources>

           Question: {question}

    4. ``text = text_of(reply).strip()`` (never ``content[0]``).
    5. ``refused = NO_ANSWER in text``  (the model looked at the sources and gave up).
    6. For every label from ``parse_citations(text)``: ``"S2"`` means the 2nd retrieved chunk. A
       label whose number is not between 1 and the number of sources is a HALLUCINATED citation:
       put it in ``bad_citations``, not in ``cited_ids``.
    7. ``cited_ids`` are chunk ids (not labels), in order of first citation -- and ``()`` if the
       answer was a refusal. ``retrieved_ids`` lists the ids that went into the prompt, S1 first.
    """
    raise NotImplementedError("exercise 8: answer_with_citations")
