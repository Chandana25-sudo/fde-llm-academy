"""Engagement 03 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare.

Same public names as exercises.py. Types, the BM25 search helper, prompts and the price table live
in ``policy_kit.py`` and are not repeated here.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Callable, Mapping, Sequence
from html import escape
from pathlib import Path
from typing import Any

# The test fixture loads this file by *path*, so make the sibling given-code module importable.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from policy_kit import (
    ANSWER_MODEL,
    ANSWER_SYSTEM,
    BM25,
    MIN_SCORE,
    REFUSAL_TEXT,
    REMINDER,
    Answer,
    Chunk,
    Citation,
    Hit,
    Policy,
    PolicyIndex,
    QACase,
    QAError,
    QAReport,
    QAResult,
    RetrievalReport,
    base_id,
    cost_usd,
    tokenize,
)
from pydantic import ValidationError


# --------------------------------------------------------------------------- exercise 1 ----
def chunk_policy(policy: Policy, max_words: int = 60) -> list[Chunk]:
    """Split one policy into searchable chunks, one per section (long sections are split)."""
    sections: list[tuple[str, list[str]]] = []
    heading: str | None = None
    paragraphs: list[str] = []
    buffer: list[str] = []

    def flush_paragraph() -> None:
        if buffer:
            paragraphs.append(" ".join(buffer))
            buffer.clear()

    def flush_section() -> None:
        flush_paragraph()
        if heading is not None and paragraphs:
            sections.append((heading, list(paragraphs)))
        paragraphs.clear()

    for line in policy.body.splitlines():
        if line.startswith("## "):
            flush_section()
            heading = line[3:].strip()
        elif heading is not None:
            if line.strip():
                buffer.append(line.strip())
            else:
                flush_paragraph()
    flush_section()

    chunks: list[Chunk] = []
    for heading_text, paras in sections:
        number = heading_text.split()[0].rstrip(".")
        base = f"{policy.id}-{number}"
        pieces: list[list[str]] = [[]]
        words = 0
        for para in paras:
            n = len(para.split())
            if pieces[-1] and words + n > max_words:
                pieces.append([])
                words = 0
            pieces[-1].append(para)
            words += n
        for i, piece in enumerate(pieces, start=1):
            chunk_id = base if len(pieces) == 1 else f"{base}#{i}"
            chunks.append(
                Chunk(chunk_id, policy.id, policy.title, heading_text, "\n\n".join(piece))
            )
    return chunks


# --------------------------------------------------------------------------- exercise 2 ----
def retrieve(
    chunks: Sequence[Chunk],
    bm25: BM25,
    question: str,
    *,
    k: int = 4,
    min_score: float = MIN_SCORE,
) -> list[Hit]:
    """The best ``k`` chunks for a question, and ONLY those that are really about it."""
    scores = bm25.scores(question)
    if len(scores) != len(chunks):
        raise ValueError(f"the index has {len(scores)} entries but {len(chunks)} chunks were given")
    ranked = [(s, c) for s, c in zip(scores, chunks, strict=True) if s > 0 and s >= min_score]
    ranked.sort(key=lambda pair: (-pair[0], pair[1].id))
    return [Hit(c, s) for s, c in ranked[:k]]


# --------------------------------------------------------------------------- exercise 3 ----
def evaluate_retrieval(
    cases: Sequence[QACase], search: Callable[[str], list[Hit]], *, k: int = 4
) -> RetrievalReport:
    """How often does the search put the evidence in front of the model?"""
    if not any(c.answerable for c in cases):
        raise ValueError("no answerable cases to evaluate retrieval on")
    n_answerable = found = 0
    reciprocal = 0.0
    misses: list[str] = []
    noisy: list[str] = []
    for case in cases:
        hits = search(case.question)[:k]
        if not case.answerable:
            if hits:
                noisy.append(case.id)
            continue
        n_answerable += 1
        ids = [base_id(h.chunk.id) for h in hits]
        first = next((rank for rank, i in enumerate(ids, start=1) if i in case.evidence), None)
        if first is not None:
            reciprocal += 1 / first
        if set(case.evidence) <= set(ids):
            found += 1
        else:
            misses.append(case.id)
    return RetrievalReport(
        n_answerable=n_answerable,
        recall_at_k=found / n_answerable,
        mrr=reciprocal / n_answerable,
        misses=misses,
        noisy=noisy,
    )


# --------------------------------------------------------------------------- exercise 4 ----
_LABEL = re.compile(r"S\d+")


def parse_citations(text: str) -> list[str]:
    """The source labels an answer cites, in order of first appearance, without duplicates."""
    found: list[str] = []
    for group in re.findall(r"\[([^\[\]]*)\]", text):
        items = [item.strip() for item in group.split(",")]
        if all(_LABEL.fullmatch(item) for item in items):
            for item in items:
                if item not in found:
                    found.append(item)
    return found


# --------------------------------------------------------------------------- exercise 5 ----
def build_prompt(question: str, hits: Sequence[Hit]) -> str:
    """The user message: numbered sources, then the question, then the reminder (last)."""
    asked = question.strip()
    if not asked:
        raise ValueError("the question is empty")
    if not hits:
        raise ValueError("no sources to answer from")
    parts = ["<sources>"]
    for number, hit in enumerate(hits, start=1):
        chunk = hit.chunk
        attrs = (
            f'id="S{number}" chunk="{escape(chunk.id, quote=True)}" '
            f'policy="{escape(chunk.policy_title, quote=True)}" '
            f'heading="{escape(chunk.heading, quote=True)}"'
        )
        parts.append(f"<source {attrs}>\n{escape(chunk.text, quote=False)}\n</source>")
    parts.append("</sources>")
    return (
        "\n".join(parts)
        + f"\n\n<question>\n{escape(asked, quote=False)}\n</question>\n\n{REMINDER}"
    )


# --------------------------------------------------------------------------- exercise 6 ----
def _squash(text: str) -> str:
    return " ".join(text.split()).casefold()


def check_answer(answer: Answer, hits: Sequence[Hit]) -> list[str]:
    """Verify an answer against the sources it was given. ``[]`` means every check passed."""
    if not answer.answerable:
        return []
    labels = {f"S{n}": hit for n, hit in enumerate(hits, start=1)}
    problems: list[str] = []
    if not answer.answer.strip():
        problems.append("empty_answer")
    markers = parse_citations(answer.answer)
    if not markers:
        problems.append("no_citation")
    problems += [f"unknown_citation:{m}" for m in markers if m not in labels]

    supported: set[str] = set()
    for quote in answer.quotes:
        hit = labels.get(quote.source)
        if hit is None:
            problems.append(f"unknown_source:{quote.source}")
        elif not quote.text.strip() or _squash(quote.text) not in _squash(hit.chunk.text):
            problems.append(f"quote_not_found:{quote.source}")
        else:
            supported.add(quote.source)
    problems += [f"unsupported_citation:{m}" for m in markers if m in labels and m not in supported]
    return list(dict.fromkeys(problems))


# --------------------------------------------------------------------------- exercise 7 ----
def answer_question(
    client: Any,
    question: str,
    hits: Sequence[Hit],
    *,
    model: str = ANSWER_MODEL,
    max_tokens: int = 1500,
) -> QAResult:
    """Answer from the retrieved sources, verify the answer, and refuse rather than guess."""
    sources = [h.chunk.id for h in hits]
    if not hits:
        return QAResult(question, "no_sources", REFUSAL_TEXT, [], [], 0.0, sources)
    try:
        response = client.messages.parse(
            model=model,
            max_tokens=max_tokens,
            system=ANSWER_SYSTEM,
            messages=[{"role": "user", "content": build_prompt(question, hits)}],
            output_format=Answer,
            output_config={"effort": "low"},
        )
    except ValidationError as exc:
        raise QAError(
            f"the reply did not match the Answer schema: {exc.error_count()} error(s)"
        ) from exc
    answer = response.parsed_output
    if answer is None:
        raise QAError(f"no parsed output (stop_reason={response.stop_reason!r})")
    cost = cost_usd(response.usage, model)
    if not answer.answerable:
        return QAResult(question, "declined", REFUSAL_TEXT, [], [], cost, sources)
    problems = check_answer(answer, hits)
    if problems:
        return QAResult(question, "rejected", REFUSAL_TEXT, [], problems, cost, sources)
    labels = {f"S{n}": hit.chunk for n, hit in enumerate(hits, start=1)}
    citations = [
        Citation(label, labels[label].id, labels[label].policy_id, labels[label].heading)
        for label in parse_citations(answer.answer)
    ]
    return QAResult(question, "answered", answer.answer.strip(), citations, [], cost, sources)


# --------------------------------------------------------------------------- exercise 8 ----
def ask(
    client: Any,
    index: PolicyIndex,
    question: str,
    *,
    k: int = 4,
    min_score: float = MIN_SCORE,
    model: str = ANSWER_MODEL,
) -> QAResult:
    """The whole product for one question: search, answer, verify; never crash on a bad reply."""
    asked = question.strip()
    if not asked:
        raise ValueError("the question is empty")
    hits = retrieve(index.chunks, index.bm25, asked, k=k, min_score=min_score)
    try:
        return answer_question(client, asked, hits, model=model)
    except QAError as exc:
        return QAResult(
            asked, "error", REFUSAL_TEXT, [], [str(exc)], 0.0, [h.chunk.id for h in hits]
        )


# --------------------------------------------------------------------------- exercise 9 ----
def evaluate_qa(cases: Sequence[QACase], results: Mapping[str, QAResult]) -> QAReport:
    """Score every answer: right, cited, and above all not invented."""
    if not cases:
        raise ValueError("no cases to evaluate")
    missing = [c.id for c in cases if c.id not in results]
    if missing:
        raise ValueError(f"missing results for: {', '.join(missing)}")

    n_answerable = n_unanswerable = 0
    accurate = refused_wrongly = answered_ok = cite_hit = 0
    cites_total = cites_good = 0
    correctly_refused = 0
    failures: list[tuple[str, str]] = []

    for case in cases:
        result = results[case.id]
        answered = result.status == "answered"
        if case.answerable:
            n_answerable += 1
            if not answered:
                refused_wrongly += 1
                failures.append((case.id, "over_refusal"))
                continue
            answered_ok += 1
            if all(phrase.casefold() in result.text.casefold() for phrase in case.must_include):
                accurate += 1
            else:
                failures.append((case.id, "wrong_answer"))
            cited = [base_id(c.chunk_id) for c in result.citations]
            cites_total += len(cited)
            cites_good += sum(c in case.evidence for c in cited)
            if any(c in case.evidence for c in cited):
                cite_hit += 1
            else:
                failures.append((case.id, "wrong_citation"))
        else:
            n_unanswerable += 1
            if answered:
                failures.append((case.id, "false_answer"))
            else:
                correctly_refused += 1

    calls = [
        results[c.id] for c in cases if results[c.id].status in {"answered", "declined", "rejected"}
    ]
    rejected = sum(r.status == "rejected" for r in calls)

    def ratio(a: int, b: int) -> float:
        return a / b if b else 0.0

    return QAReport(
        n=len(cases),
        n_answerable=n_answerable,
        n_unanswerable=n_unanswerable,
        answer_accuracy=ratio(accurate, n_answerable),
        over_refusal_rate=ratio(refused_wrongly, n_answerable),
        citation_hit_rate=ratio(cite_hit, answered_ok),
        citation_precision=ratio(cites_good, cites_total),
        refusal_accuracy=ratio(correctly_refused, n_unanswerable),
        false_answer_rate=ratio(n_unanswerable - correctly_refused, n_unanswerable),
        rejected_rate=ratio(rejected, len(calls)),
        total_cost_usd=sum(results[c.id].cost_usd for c in cases),
        failures=failures,
    )


# -------------------------------------------------------------------------- exercise 10 ----
def diagnose_misses(
    cases: Sequence[QACase],
    chunks: Sequence[Chunk],
    search: Callable[[str], list[Hit]],
    *,
    k: int = 4,
) -> dict[str, list[str]]:
    """Why did the search miss? A vocabulary gap points at embeddings; a ranking miss does not."""
    body_tokens: dict[str, set[str]] = {}
    for chunk in chunks:
        body_tokens.setdefault(base_id(chunk.id), set()).update(tokenize(chunk.text))
    report: dict[str, list[str]] = {"vocabulary_gap": [], "ranking": []}
    for case in cases:
        if not case.answerable:
            continue
        found = {base_id(h.chunk.id) for h in search(case.question)[:k]}
        absent = [e for e in case.evidence if e not in found]
        if not absent:
            continue
        evidence_words: set[str] = set()
        for section in absent:
            evidence_words |= body_tokens.get(section, set())
        shared = set(tokenize(case.question)) & evidence_words
        report["ranking" if shared else "vocabulary_gap"].append(case.id)
    return report
