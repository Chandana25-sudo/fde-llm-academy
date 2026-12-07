"""Module 10 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare.

The whole module in one sentence: a RAG system is a *search engine* (exercises 1-6) bolted to a
*prompt* (exercises 7-8). Everything here runs offline: BM25 and the toy embedding are plain
Python, and the model is whatever ``client`` you hand in (the tests hand in a FakeAnthropic).
"""

from __future__ import annotations

import math
import re
import zlib
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from academy.config import MODEL
from academy.llm import text_of

DATA_DIR = Path(__file__).resolve().parent / "data" / "acme_handbook"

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
    """Lowercase, split into ``[a-z0-9]`` words, drop stopwords."""
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOPWORDS]


# --------------------------------------------------------------------------- exercise 2 ----
def chunk_text(text: str, size: int, overlap: int = 0) -> list[str]:
    """Fixed-size character windows; each window starts ``size - overlap`` after the last."""
    if size <= 0:
        raise ValueError("size must be > 0")
    if overlap < 0 or overlap >= size:
        raise ValueError("overlap must be >= 0 and < size")
    step = size - overlap
    chunks: list[str] = []
    start = 0
    while start < len(text):
        chunks.append(text[start : start + size])
        if start + size >= len(text):  # this window already reaches the end: stop, or the next
            break  # one would be a useless tail that is entirely inside the overlap
        start += step
    return chunks


# --------------------------------------------------------------------------- exercise 3 ----
def chunk_paragraphs(text: str, max_chars: int = 500) -> list[str]:
    """Pack whole paragraphs into chunks of at most ``max_chars`` (a heading sticks to its text)."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]

    # Step 1: glue each heading line to the paragraph after it, so a chunk never *ends* on a
    # heading whose content landed in the next chunk.
    units: list[str] = []
    carry = ""
    for para in paragraphs:
        if para.startswith("#") and "\n" not in para:
            carry = f"{carry}\n{para}" if carry else para
            continue
        units.append(f"{carry}\n{para}" if carry else para)
        carry = ""
    if carry:  # a heading at the very end of the document has nothing to stick to
        units.append(carry)

    # Step 2: greedily pack units. A unit longer than max_chars becomes its own chunk (we do not
    # split inside a paragraph -- that is what chunk_text is for).
    chunks: list[str] = []
    current = ""
    for unit in units:
        candidate = f"{current}\n\n{unit}" if current else unit
        if current and len(candidate) > max_chars:
            chunks.append(current)
            current = unit
        else:
            current = candidate
    if current:
        chunks.append(current)
    return chunks


def build_chunks(docs: dict[str, str], max_chars: int = 500) -> list[Chunk]:
    """Chunk every document and give each piece a stable id (given)."""
    return [
        Chunk(id=f"{doc_id}#{i}", doc_id=doc_id, text=piece)
        for doc_id, text in docs.items()
        for i, piece in enumerate(chunk_paragraphs(text, max_chars))
    ]


# --------------------------------------------------------------------------- exercise 4 ----
class BM25Index:
    """Okapi BM25 keyword search, from scratch."""

    def __init__(self, chunks: Iterable[Chunk], k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks = list(chunks)
        self.k1 = k1
        self.b = b
        # Term counts per chunk, and chunk lengths, are all BM25 needs -- compute them once.
        self._tf = [Counter(tokenize(c.text)) for c in self.chunks]
        self._len = [sum(tf.values()) for tf in self._tf]
        n = len(self.chunks)
        self._avgdl = sum(self._len) / n if n else 0.0
        df: Counter[str] = Counter()
        for tf in self._tf:
            df.update(tf.keys())  # +1 per *chunk* containing the term (not per occurrence)
        # The "+1" inside the log (Lucene's variant) keeps idf positive even for terms that
        # appear in more than half of the chunks.
        self._idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def _score(self, terms: set[str], i: int) -> float:
        tf, dl = self._tf[i], self._len[i]
        total = 0.0
        for term in terms:
            f = tf.get(term, 0)
            if f == 0:
                continue
            norm = f + self.k1 * (1 - self.b + self.b * dl / self._avgdl)
            total += self._idf[term] * f * (self.k1 + 1) / norm
        return total

    def search(self, query: str, k: int = 3) -> list[Hit]:
        terms = set(tokenize(query))  # a repeated query word does not count twice
        hits = [Hit(c, self._score(terms, i)) for i, c in enumerate(self.chunks)]
        hits = [h for h in hits if h.score > 0]
        hits.sort(key=lambda h: -h.score)  # sort is stable: ties keep corpus order
        return hits[:k]


# --------------------------------------------------------------------------- exercise 5 ----
def embed_hash(text: str, dim: int = 1024) -> list[float]:
    """Toy embedding: hash every token into one of ``dim`` buckets, then L2-normalise."""
    vec = [0.0] * dim
    for token in tokenize(text):
        # crc32, NOT the built-in hash(): hash() of a str is salted differently in every Python
        # process, so vectors computed yesterday would not match vectors computed today.
        vec[zlib.crc32(token.encode()) % dim] += 1.0
    norm = math.sqrt(sum(v * v for v in vec))
    return [v / norm for v in vec] if norm else vec


def cosine(a: list[float], b: list[float]) -> float:
    """Cosine similarity: 1.0 = same direction, 0.0 = unrelated. 0.0 if either is all zeros."""
    if len(a) != len(b):
        raise ValueError(f"dimension mismatch: {len(a)} vs {len(b)}")
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / norm if norm else 0.0


# --------------------------------------------------------------------------- exercise 6 ----
class VectorIndex:
    """Nearest-neighbour search over embeddings (brute force: fine up to ~100k chunks)."""

    def __init__(self, chunks: Iterable[Chunk], dim: int = 1024) -> None:
        self.chunks = list(chunks)
        self.dim = dim
        self._vectors = [embed_hash(c.text, dim) for c in self.chunks]

    def search(self, query: str, k: int = 3) -> list[Hit]:
        q = embed_hash(query, self.dim)
        hits = [Hit(c, cosine(q, v)) for c, v in zip(self.chunks, self._vectors, strict=True)]
        hits = [h for h in hits if h.score > 0]
        hits.sort(key=lambda h: -h.score)
        return hits[:k]


# --------------------------------------------------------------------------- exercise 7 ----
def build_context(chunks: list[Chunk]) -> str:
    """Number the chunks S1, S2, ... and wrap each in a ``<source>`` tag."""
    blocks = [
        f'<source id="S{i}" doc="{chunk.doc_id}">\n{chunk.text}\n</source>'
        for i, chunk in enumerate(chunks, start=1)
    ]
    return "\n\n".join(blocks)


_CITATION = re.compile(r"\[(S\d+(?:\s*,\s*S\d+)*)\]")


def parse_citations(text: str) -> list[str]:
    """Labels cited in ``text`` ("S1", "S3"), each once, in order of first appearance."""
    labels: list[str] = []
    for group in _CITATION.findall(text):
        for label in re.split(r"\s*,\s*", group):
            if label not in labels:
                labels.append(label)
    return labels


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
    """Retrieve -> assemble -> generate -> parse citations, refusing when there is no evidence."""
    hits = [h for h in index.search(question, k) if h.score > min_score]

    # Refusal path 1: nothing relevant was retrieved. Do not even call the model -- it is free,
    # instant, and it removes the temptation to answer from memory.
    if not hits:
        return Answer(text=NO_ANSWER, cited_ids=(), retrieved_ids=(), refused=True)

    chunks = [h.chunk for h in hits]
    user = f"<sources>\n{build_context(chunks)}\n</sources>\n\nQuestion: {question}"
    reply = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user}],
    )
    text = text_of(reply).strip()

    # Refusal path 2: the model looked at the sources and said they do not answer the question.
    refused = NO_ANSWER in text

    cited: list[str] = []
    bad: list[str] = []
    for label in parse_citations(text):
        position = int(label[1:])
        if 1 <= position <= len(chunks):
            cited.append(chunks[position - 1].id)
        else:  # a citation to a source we never sent: a hallucinated reference
            bad.append(label)
    return Answer(
        text=text,
        cited_ids=() if refused else tuple(cited),
        retrieved_ids=tuple(c.id for c in chunks),
        refused=refused,
        bad_citations=tuple(bad),
    )
