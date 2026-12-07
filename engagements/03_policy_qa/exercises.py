"""Engagement 03 -- YOUR exercises. Implement each function, then run:

    uv run pytest engagements/03_policy_qa -x -q     # stops at the first failure

Work top to bottom: later exercises reuse earlier ones, and the README tells you which STAGE of the
engagement each one belongs to. Stuck? Read the docstring, the matching README section, and only
then peek at solutions.py.

Everything you are NOT asked to write (the data types, the BM25 search helper, the answering
prompt, the price table, six fictional policies, an offline stand-in model) is given complete in
``policy_kit.py`` and ``data/``.

Habit to keep: every function that talks to Claude takes ``client`` as its FIRST argument and never
creates one. That is what lets the tests -- and your offline lessons -- swap in a fake.
"""

from __future__ import annotations

import re  # noqa: F401  (exercises 4, 6)
import sys
from collections.abc import Callable, Mapping, Sequence
from html import escape  # noqa: F401  (exercise 5)
from pathlib import Path
from typing import Any

# The test fixture loads this file by *path*, so make the sibling given-code module importable.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from policy_kit import (  # noqa: F401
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
from pydantic import ValidationError  # noqa: F401  (exercise 7)


# =========================================================================================
# STAGE 1 -- Know the library
# =========================================================================================
# --------------------------------------------------------------------------- exercise 1 ----
def chunk_policy(policy: Policy, max_words: int = 60) -> list[Chunk]:
    """Split one policy into searchable chunks: one per section, long sections split.

    ``policy.body`` is markdown. A line starting with ``"## "`` starts a section whose heading is
    the rest of the line, e.g. ``"2.3 Ground transport"``. Under it come paragraphs: runs of
    non-blank lines, separated by blank lines. A paragraph's lines are joined with single spaces.

    For each section (in order; a section with no text is skipped):

    * the section number is the first word of the heading without a trailing dot
      (``"2.3"``, ``"5"``); the base id is ``f"{policy.id}-{number}"`` -> ``"TRV-2.3"``
    * pack the paragraphs, in order, into pieces of AT MOST ``max_words`` words (count with
      ``len(paragraph.split())``). Start a new piece when adding the next paragraph would exceed the
      limit. A paragraph is never cut: one that is longer than ``max_words`` becomes a piece alone.
    * one piece -> chunk id is the base id; several pieces -> ``"TRV-2.3#1"``, ``"TRV-2.3#2"``, ...
    * ``Chunk(id, policy.id, policy.title, heading, text)`` where ``text`` joins the piece's
      paragraphs with a blank line (``"\\n\\n"``)

    Why chunk by section? A policy clause is the natural unit of meaning, and its heading number is
    something an employee can look up. Why split long ones? A chunk should hold one idea, so the
    right words stand out to the search and the prompt stays short.
    """
    raise NotImplementedError("exercise 1: chunk_policy")


# =========================================================================================
# STAGE 2 -- Find the evidence
# =========================================================================================
# --------------------------------------------------------------------------- exercise 2 ----
def retrieve(
    chunks: Sequence[Chunk],
    bm25: BM25,
    question: str,
    *,
    k: int = 4,
    min_score: float = MIN_SCORE,
) -> list[Hit]:
    """The best ``k`` chunks for a question, and ONLY those that are really about it.

    ``bm25.scores(question)`` gives one score per chunk, in the order of ``chunks``. If the two
    lengths differ, raise ``ValueError`` (the index is stale: a classic silent bug).

    Return ``Hit(chunk, score)`` for the chunks with ``score > 0`` AND ``score >= min_score``,
    best first, ties broken by ``chunk.id``, at most ``k`` of them. An empty list is a normal,
    useful answer: it means "the library has nothing about this", and later it makes the refusal
    free (no model call at all).
    """
    raise NotImplementedError("exercise 2: retrieve")


# --------------------------------------------------------------------------- exercise 3 ----
def evaluate_retrieval(
    cases: Sequence[QACase], search: Callable[[str], list[Hit]], *, k: int = 4
) -> RetrievalReport:
    """How often does the search put the evidence in front of the model?

    ``search(question)`` returns hits; look only at the first ``k``. Compare using
    ``base_id(hit.chunk.id)`` (so ``"TRV-2.3#2"`` counts as ``"TRV-2.3"``) against ``case.evidence``.

    * ``n_answerable``: number of cases with ``answerable=True``. None -> ``ValueError``.
    * ``recall_at_k``: share of answerable cases where EVERY evidence section appears in the first
      ``k`` hits (the answer needs all of them)
    * ``mrr``: mean over answerable cases of ``1 / rank`` of the first hit that is an evidence
      section (rank counts from 1; 0 when none is found)
    * ``misses``: ids of answerable cases that failed the recall test, in case order
    * ``noisy``: ids of UNanswerable cases for which ``search`` returned anything at all
      (the retrieval alone would not have refused them)
    """
    raise NotImplementedError("exercise 3: evaluate_retrieval")


# =========================================================================================
# STAGE 3 -- Ask grounded, and check the answer in code
# =========================================================================================
# --------------------------------------------------------------------------- exercise 4 ----
def parse_citations(text: str) -> list[str]:
    """The source labels an answer cites, in order of first appearance, without duplicates.

    A citation is a bracket group whose items are ALL labels of the form ``S`` plus digits, separated
    by commas: ``[S1]``, ``[S2, S3]``, and ``[S1][S4]`` (two groups). Anything else is ignored:
    ``[s1]`` (lower case), ``[Section 2]``, ``[S1, see below]`` (one item is not a label),
    ``[]``. ``"See [S2, S1] and [S2]"`` -> ``["S2", "S1"]``.

    You will use this twice: to find which sources an answer relies on, and to catch labels the
    model made up.
    """
    raise NotImplementedError("exercise 4: parse_citations")


# --------------------------------------------------------------------------- exercise 5 ----
def build_prompt(question: str, hits: Sequence[Hit]) -> str:
    """The user message: numbered sources, then the question, then the reminder LAST.

    Exactly this layout (``\\n`` between lines):

        <sources>
        <source id="S1" chunk="TRV-2.3#1" policy="Travel and Expenses Policy" heading="2.3 Ground transport">
        {chunk text}
        </source>
        <source id="S2" ...>
        ...
        </source>
        </sources>

        <question>
        {the question}
        </question>

        {REMINDER}

    * labels are ``S1``, ``S2``, ... in the order of ``hits``
    * attribute values: ``html.escape(value, quote=True)``; the chunk text and the question:
      ``html.escape(text, quote=False)``. The policy text is trusted, the employee's question is
      NOT, and a source attribute is still a place for a stray ``"`` to break the tag.
    * the question is stripped; a blank question -> ``ValueError``; no hits -> ``ValueError``
    * never include retrieval scores or anything else about how the hits were found
    * the reminder comes AFTER the data, because the last instruction is the one the model weighs most
    """
    raise NotImplementedError("exercise 5: build_prompt")


# --------------------------------------------------------------------------- exercise 6 ----
def check_answer(answer: Answer, hits: Sequence[Hit]) -> list[str]:
    """Verify an answer against the sources it was given. ``[]`` means every check passed.

    The labels offered to the model are ``S1..Sn`` in the order of ``hits``. If
    ``answer.answerable`` is false there is nothing to verify: return ``[]``. Otherwise collect,
    in this order, without duplicates:

    1. ``"empty_answer"`` when ``answer.answer`` is blank
    2. ``"no_citation"`` when ``parse_citations(answer.answer)`` finds nothing
    3. ``"unknown_citation:S9"`` for each cited label that was not offered
    4. for each of ``answer.quotes``: ``"unknown_source:S9"`` when its ``source`` was not offered, or
       ``"quote_not_found:S2"`` when its text is empty or is NOT a verbatim substring of that
       source's chunk text. Compare with whitespace collapsed (``" ".join(s.split())``) and
       case-folded. Wording must be the model's copy, not its paraphrase.
    5. ``"unsupported_citation:S2"`` for each cited, offered label with no verified quote

    This is the whole idea of grounding in code: the model may say anything, but only words that
    really exist in a source we gave it can back a claim. Note what it does NOT prove: a real quote
    can still be irrelevant to the question. That is what the evaluation in stage 5 measures.
    """
    raise NotImplementedError("exercise 6: check_answer")


# =========================================================================================
# STAGE 4 -- Answer, or refuse
# =========================================================================================
# --------------------------------------------------------------------------- exercise 7 ----
def answer_question(
    client: Any,
    question: str,
    hits: Sequence[Hit],
    *,
    model: str = ANSWER_MODEL,
    max_tokens: int = 1500,
) -> QAResult:
    """Answer from the retrieved sources, verify the answer, and refuse rather than guess.

    ``sources`` below is the list of ``hit.chunk.id`` offered to the model.

    * no hits -> NO API call: ``QAResult(question, "no_sources", REFUSAL_TEXT, [], [], 0.0, [])``
    * otherwise call ``client.messages.parse(...)`` ONCE with:

          model=model, max_tokens=max_tokens,
          system=ANSWER_SYSTEM,
          messages=[{"role": "user", "content": build_prompt(question, hits)}],
          output_format=Answer,
          output_config={"effort": "low"}

    * ``pydantic.ValidationError`` -> raise ``QAError``; ``parsed_output is None`` (a refusal or a
      cut-off) -> raise ``QAError`` with the ``stop_reason`` in the message. Other exceptions
      (``anthropic.APIError`` ...) propagate untouched.
    * ``cost = cost_usd(response.usage, model)`` and then the status of the result:
        - the model set ``answerable`` false -> ``"declined"``, text ``REFUSAL_TEXT``
        - ``check_answer`` found problems -> ``"rejected"``, text ``REFUSAL_TEXT``, ``problems`` =
          the list. An answer that fails verification is NEVER shown, but it was paid for.
        - otherwise -> ``"answered"``: text = the answer stripped, ``citations`` = one ``Citation(label,
          chunk.id, chunk.policy_id, chunk.heading)`` per label in ``parse_citations``, in that order
    * every ``QAResult`` carries ``question``, ``cost_usd`` and ``sources``.
    """
    raise NotImplementedError("exercise 7: answer_question")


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
    """The whole product for one question: search, answer, verify; never crash on a bad reply.

    1. strip the question; blank -> ``ValueError``
    2. ``retrieve(index.chunks, index.bm25, question, k=k, min_score=min_score)``
    3. ``answer_question(client, question, hits, model=model)``
    4. a ``QAError`` becomes a result instead of an exception: status ``"error"``, text
       ``REFUSAL_TEXT``, ``problems=[str(error)]``, cost 0.0, ``sources`` = the ids of the hits.
       The employee gets an honest "I don't know", never a stack trace and never a guess.

    Other exceptions (an API outage) propagate: that is an incident, not an answer.
    """
    raise NotImplementedError("exercise 8: ask")


# =========================================================================================
# STAGE 5 -- Evaluate: faithful, cited, and honest about what it does not know
# =========================================================================================
# --------------------------------------------------------------------------- exercise 9 ----
def evaluate_qa(cases: Sequence[QACase], results: Mapping[str, QAResult]) -> QAReport:
    """Score every answer: right, cited, and above all not invented.

    ``results`` maps case id to the ``QAResult`` that ``ask`` produced. No cases -> ``ValueError``;
    a case without a result -> ``ValueError`` naming it. "Answered" means ``status == "answered"``.
    Every ratio with a zero denominator is 0.0.

    For ANSWERABLE cases:
      * ``over_refusal_rate``: not answered / n_answerable. Failure kind ``"over_refusal"``.
      * for the answered ones: ``wrong_answer`` when some ``must_include`` phrase is missing from the
        text (case-insensitive); ``wrong_citation`` when no cited chunk (by ``base_id``) is in
        ``case.evidence``
      * ``answer_accuracy``: answered with every ``must_include`` phrase / n_answerable
      * ``citation_hit_rate``: answered cases with at least one evidence citation / answered cases
      * ``citation_precision``: citations that point at evidence / all citations, over the answered

    For UNanswerable cases:
      * ``refusal_accuracy``: cases NOT answered / n_unanswerable
      * ``false_answer_rate``: cases answered / n_unanswerable. THE dangerous number. Failure kind
        ``"false_answer"``.

    Also: ``rejected_rate`` = results with status ``"rejected"`` / results with status answered,
    declined or rejected (those where the model was called); ``total_cost_usd`` = the sum of
    ``cost_usd``; ``failures`` = ``(case_id, kind)`` pairs in case order (``wrong_answer`` before
    ``wrong_citation`` for the same case).
    """
    raise NotImplementedError("exercise 9: evaluate_qa")


# =========================================================================================
# STAGE 6 -- When is keyword search not enough?
# =========================================================================================
# -------------------------------------------------------------------------- exercise 10 ----
def diagnose_misses(
    cases: Sequence[QACase],
    chunks: Sequence[Chunk],
    search: Callable[[str], list[Hit]],
    *,
    k: int = 4,
) -> dict[str, list[str]]:
    """Why did the search miss? A vocabulary gap points at embeddings; a ranking miss does not.

    For each ANSWERABLE case whose evidence sections are not all in the first ``k`` hits (compare by
    ``base_id``), look at the evidence sections that are missing. Take the tokens of the question
    (``tokenize``) and the tokens of those sections' BODY text (``tokenize(chunk.text)`` over every
    chunk whose ``base_id`` is a missing section; the title and heading are ignored on purpose).

    * no token in common -> ``"vocabulary_gap"``: the question and the policy use different words
      for the same idea ("passed away" vs "death"). Keyword search can never fix that: this is
      when embeddings (semantic search) earn their cost.
    * at least one token in common -> ``"ranking"``: the words are there but other chunks scored
      higher. Fix chunking, the threshold, ``k`` or query handling first.

    Return ``{"vocabulary_gap": [case ids], "ranking": [case ids]}`` (both keys always present, ids
    in case order).
    """
    raise NotImplementedError("exercise 10: diagnose_misses")
