"""Engagement 02 -- YOUR exercises. Implement each function, then run:

    uv run pytest engagements/02_invoice_extraction -x -q     # stops at the first failure

Work top to bottom: later exercises reuse earlier ones, and the README tells you which STAGE of the
engagement each one belongs to. Stuck? Read the docstring, the matching README section, and only
then peek at solutions.py.

Everything you are NOT asked to write (the Invoice schema, the extraction prompt, the price table,
the table of how each field is compared, an offline stand-in model) is given complete in
``invoice_kit.py``.

Habit to keep: every function that talks to Claude takes ``client`` as its FIRST argument and never
creates one. That is what lets the tests -- and your offline lessons -- swap in a fake.
"""

from __future__ import annotations

import re  # noqa: F401  (exercises 1, 4, 6)
import sys
from collections.abc import Mapping, Sequence  # noqa: F401
from datetime import date  # noqa: F401  (exercise 4)
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation  # noqa: F401  (exercises 1, 2)
from difflib import SequenceMatcher  # noqa: F401  (exercise 6)
from html import escape  # noqa: F401  (exercise 3)
from pathlib import Path
from typing import Any

# The test fixture loads this file by *path*, so make the sibling given-code module importable.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from invoice_kit import (  # noqa: F401
    CRITICAL_FIELDS,
    EXTRACT_MODEL,
    EXTRACT_SYSTEM,
    FIELD_KINDS,
    FUZZY_THRESHOLD,
    LINE_DESC_THRESHOLD,
    MONEY_TOLERANCE,
    PRICES,
    SCALAR_FIELDS,
    CostEstimate,
    ExtractionError,
    FieldReport,
    Invoice,
    LineItem,
    LLMCall,
    ProcessResult,
    Reconciliation,
    ReviewItem,
    cost_usd,
)
from pydantic import ValidationError  # noqa: F401  (exercise 3)


# =========================================================================================
# STAGE 1 -- Money you can trust
# =========================================================================================
# --------------------------------------------------------------------------- exercise 1 ----
def parse_amount(text: str | None) -> Decimal | None:
    """Turn the many ways humans (and OCR) write money into an exact ``Decimal``.

    The model is asked for plain "1234.50" strings, but not every string it returns is clean, and
    your own checks must never trust a float. Rules, in this order:

    * ``None``, an empty string, or a lone dash ("—", an empty table cell) -> ``None``
    * strip currency symbols ``$ € £ ¥`` and codes like ``USD``, ``EUR``, ``CZK``, ``Kč``
    * negative when it starts with ``-`` (also the unicode minus "\\u2212" and the en dash), ends
      with ``-``, or is wrapped in parentheses: ``(49.98)`` -> ``-49.98``
    * remove spaces (also non-breaking) and apostrophes: ``12 345,60`` and ``1'234.50`` are
      thousands groups
    * both ``.`` and ``,`` present -> the LAST one is the decimal separator:
      ``1,234.50`` and ``1.234,50`` are both 1234.50
    * only one kind of separator:
        - it appears more than once -> thousands separators (``1.234.567`` -> 1234567)
        - it appears once, with exactly 3 digits after it and 1 to 3 digits before it (and the part
          before is not ``0``) -> thousands (``1,234`` -> 1234; ``1.234`` -> 1234)
        - otherwise it is the decimal separator (``12,5`` -> 12.5; ``0,500`` -> 0.500)
    * OCR confusables inside an otherwise numeric string: ``O``/``o`` -> 0, ``l``/``I`` -> 1
      (``12O.5O`` -> 120.50)
    * anything else (``"N/A"``, ``"twelve"``) -> ``ValueError``

    Hint: build the ``Decimal`` from a clean string; ``Decimal(0.1)`` from a float is the bug this
    whole exercise exists to avoid.
    """
    raise NotImplementedError("exercise 1: parse_amount")


# --------------------------------------------------------------------------- exercise 2 ----
def reconcile(invoice: Invoice, *, tolerance: Decimal = MONEY_TOLERANCE) -> Reconciliation:
    """Do the numbers on the invoice add up? Decimal arithmetic, never floats.

    Parse every amount with ``parse_amount``. Checks, collected as short issue codes:

    * an amount that does not parse -> ``"bad_amount:<where>"`` where ``<where>`` is ``subtotal``,
      ``tax``, ``total`` or ``line_<n>`` (n counts from 1). A missing amount (``None``) is NOT an
      issue by itself: it only means the checks that need it are skipped.
    * a line with quantity, unit price and amount all readable, where
      ``quantity * unit_price`` rounded to cents (``ROUND_HALF_UP``) differs from the amount by
      more than ``tolerance`` -> ``"line_math:line_<n>"``
    * ``computed_subtotal`` = the sum of the line amounts. It is ``None`` when there are no lines
      or when any line amount is unreadable.
    * ``subtotal`` given and ``computed_subtotal`` known, differing by more than ``tolerance`` ->
      ``"subtotal_mismatch"``
    * the "base" is the printed subtotal if there is one, else ``computed_subtotal``. With a base
      and a printed ``total``: if ``base + tax`` (tax missing counts as 0) differs from the total by
      more than ``tolerance`` -> ``"total_mismatch"``

    Issue order: per-line issues in line order, then ``bad_amount`` for subtotal, tax, total (in
    that order), then ``subtotal_mismatch``, then ``total_mismatch``. ``ok`` is ``not issues``.

    Why not trust the model's own arithmetic? Because the printed numbers are the evidence: when
    they disagree with each other, either the vendor made a mistake or the model misread a digit,
    and either way a person must look.
    """
    raise NotImplementedError("exercise 2: reconcile")


# =========================================================================================
# STAGE 2 -- Structured extraction
# =========================================================================================
# --------------------------------------------------------------------------- exercise 3 ----
def extract_invoice(
    client: Any,
    text: str,
    *,
    model: str = EXTRACT_MODEL,
    max_tokens: int = 4096,
) -> LLMCall[Invoice]:
    """OCR text in, validated ``Invoice`` out. Retries ONCE with a bigger budget on truncation.

    Call ``client.messages.parse(...)`` with:

        model=model, max_tokens=<budget>,
        system=EXTRACT_SYSTEM,
        messages=[{"role": "user", "content": <the document, wrapped>}],
        output_format=Invoice,
        output_config={"effort": "low"}

    The document is wrapped as ``"<invoice>\\n" + escape(text, quote=False) + "\\n</invoice>"``: the
    system prompt promises the model the document is data, and escaping ``< > &`` means a vendor
    cannot close the tag early and write instructions after it.

    Outcomes:
      * ``parsed_output`` present -> return ``LLMCall(value=<Invoice>, usage=response.usage,
        model=model)`` (usage of the call that succeeded)
      * a long invoice cut off at ``max_tokens`` shows up as ``pydantic.ValidationError`` (broken
        JSON) or as ``parsed_output is None`` with ``stop_reason == "max_tokens"``. Retry ONCE with
        the budget doubled. A second failure -> ``ExtractionError``.
      * ``parsed_output is None`` for any other reason (a refusal) -> ``ExtractionError`` straight
        away, no retry: asking again does not change a refusal, it only costs money. Put the
        ``stop_reason`` in the message.
      * any other exception (``anthropic.APIError`` ...) propagates untouched.
    """
    raise NotImplementedError("exercise 3: extract_invoice")


# =========================================================================================
# STAGE 3 -- Trust, but verify: flagging and the review queue
# =========================================================================================
# --------------------------------------------------------------------------- exercise 4 ----
def review_reasons(
    invoice: Invoice, recon: Reconciliation, *, high_value: Decimal = Decimal("10000")
) -> list[str]:
    """Why a person must look at this invoice. ``[]`` means straight-through processing.

    Return the reasons in THIS order (no duplicates):

    1. ``"missing:<field>"`` for each of ``vendor_name``, ``invoice_number``, ``invoice_date``,
       ``currency``, ``total`` that is ``None`` or blank (in that order)
    2. ``"model_uncertain:<field>"`` for each distinct name in ``invoice.uncertain_fields`` that is
       in ``CRITICAL_FIELDS`` (in the order the model listed them). Doubts about other fields
       (``po_number``, ``notes`` ...) do not stop the invoice.
    3. ``"arith:<issue>"`` for each issue in ``recon.issues``
    4. ``"invalid_date:<field>"`` for ``invoice_date`` / ``due_date`` when present but not a real
       ``YYYY-MM-DD`` date (``"2024-02-30"`` and ``"03/04/2024"`` are both invalid); and
       ``"due_before_invoice"`` when both are valid and the due date is earlier
    5. ``"no_line_items"`` when ``line_items`` is empty
    6. ``"high_value"`` when the absolute total is at least ``high_value`` (use ``parse_amount``;
       an unreadable total is already reported by ``recon``, so do not crash on it)

    The model's own ``uncertain_fields`` is WEAK evidence: models are often confidently wrong, so
    the deterministic checks (2-6) matter more than the model's self-doubt.
    """
    raise NotImplementedError("exercise 4: review_reasons")


# --------------------------------------------------------------------------- exercise 5 ----
class ReviewQueue:
    """Where uncertain invoices wait for a person, and where accepted ones are recorded.

    Items live in ``self.items: dict[str, ReviewItem]`` keyed by document id (create it in
    ``__init__``). ``ReviewItem`` is in ``invoice_kit.py``; its ``status`` is one of
    ``"auto_accepted"``, ``"pending"``, ``"reviewed"``.

    ``submit(doc_id, invoice, reasons)``
        Record a new item and return it. ``reasons`` empty -> status ``"auto_accepted"``; otherwise
        ``"pending"``. Store a COPY of ``reasons``. A ``doc_id`` already in the queue ->
        ``ValueError``. ``invoice=None`` (extraction failed) with no reasons -> ``ValueError``:
        something that failed must say why.

    ``next_for_review()``
        The pending item a person should open next: the one with the MOST reasons (worst first),
        ties broken by ``doc_id``. ``None`` when nothing is pending.

    ``resolve(doc_id, corrected, reviewer)``
        A person finished the item. Unknown id -> ``KeyError``. Blank ``reviewer`` ->
        ``ValueError`` (a correction nobody signed is not an audit trail). Not pending ->
        ``ValueError``. Otherwise set status ``"reviewed"``, ``corrected``, ``reviewer``; return the item.

    ``final_invoice(doc_id)``
        The invoice downstream systems may use: the corrected one when reviewed, the extracted one
        when auto-accepted. Still pending -> ``ValueError`` (never ship an unchecked invoice).
        Unknown id -> ``KeyError``.

    ``stats()``
        ``{"total", "auto_accepted", "pending", "reviewed", "auto_rate"}`` where ``auto_rate`` is
        auto_accepted / total (0.0 for an empty queue). It is the number the customer cares about.
    """

    def __init__(self) -> None:
        raise NotImplementedError("exercise 5: ReviewQueue.__init__")

    def submit(self, doc_id: str, invoice: Invoice | None, reasons: list[str]) -> ReviewItem:
        raise NotImplementedError("exercise 5: ReviewQueue.submit")

    def next_for_review(self) -> ReviewItem | None:
        raise NotImplementedError("exercise 5: ReviewQueue.next_for_review")

    def resolve(self, doc_id: str, corrected: Invoice, reviewer: str) -> ReviewItem:
        raise NotImplementedError("exercise 5: ReviewQueue.resolve")

    def final_invoice(self, doc_id: str) -> Invoice:
        raise NotImplementedError("exercise 5: ReviewQueue.final_invoice")

    def stats(self) -> dict[str, float]:
        raise NotImplementedError("exercise 5: ReviewQueue.stats")


# =========================================================================================
# STAGE 4 -- Field-level evaluation
# =========================================================================================
# --------------------------------------------------------------------------- exercise 6 ----
def similarity(a: str, b: str) -> float:
    """0.0 to 1.0: how alike two company names or descriptions are.

    Normalise BOTH strings first:

    * case-fold; replace ``&`` with ``and``; delete ``.`` and ``'``
    * split into words (``re.findall(r"\\w+", ...)``)
    * drop trailing legal suffixes -- ``inc llc ltd gmbh co corp sro plc ag bv sa limited company``
      -- repeatedly, but never drop the last remaining word
    * join the words with no separator

    Then the score is ``difflib.SequenceMatcher(None, a_norm, b_norm).ratio()``. Two empty
    normalised strings -> 1.0; exactly one empty -> 0.0.

    So "Kestrel Freight GmbH" == "KESTREL FREIGHT" (1.0), and OCR noise like "Kestrel Fre1ght"
    still scores above 0.9.
    """
    raise NotImplementedError("exercise 6: similarity")


# --------------------------------------------------------------------------- exercise 7 ----
def field_matches(field: str, gold: str | None, pred: str | None) -> bool:
    """Is the predicted value correct, judged the way THIS field should be judged?

    ``FIELD_KINDS[field]`` says how (an unknown field -> ``KeyError``). Both values ``None`` ->
    ``True`` (correctly absent); exactly one ``None`` -> ``False``. Otherwise:

    * ``"exact"``   -> equal after ``.strip()`` (case-sensitive: "INV-1001" is not "inv-1001")
    * ``"numeric"`` -> both parse with ``parse_amount`` and differ by at most ``MONEY_TOLERANCE``
                       ("1500", "1500.00" and "1,500.00" are the same amount); an unparseable value
                       is simply wrong, not an error
    * ``"fuzzy"``   -> ``similarity(gold, pred) >= FUZZY_THRESHOLD``

    Why three kinds? An exact match on a vendor name punishes "Acme Inc." vs "ACME INC" for
    nothing, while a fuzzy match on an invoice number would accept the wrong invoice.
    """
    raise NotImplementedError("exercise 7: field_matches")


# --------------------------------------------------------------------------- exercise 8 ----
def evaluate_extraction(
    gold: Mapping[str, Invoice], pred: Mapping[str, Invoice | None]
) -> FieldReport:
    """Field-level scores of predictions against gold extractions (both keyed by document id).

    ``gold`` must not be empty (``ValueError``). A document that is missing from ``pred`` or maps to
    ``None`` counts as wrong in every field and is listed in ``failed`` (in gold order). Extra ids
    in ``pred`` are ignored.

    * ``field_accuracy[f]``: share of gold documents where ``field_matches(f, ...)`` holds, for
      every ``f`` in ``SCALAR_FIELDS``
    * line items are matched greedily, in gold order: a gold line matches the first still-unused
      predicted line whose amount is within ``MONEY_TOLERANCE`` AND whose description has
      ``similarity >= LINE_DESC_THRESHOLD``. ``tp`` = matched lines.
      ``line_precision = tp / predicted lines``, ``line_recall = tp / gold lines``, both summed
      over ALL documents (micro-average); a zero denominator gives 0.0.
    * ``doc_exact_rate``: share of documents where every scalar field matches AND every gold line
      is matched AND there are no extra predicted lines
    * ``mismatches``: ``(doc_id, field)`` pairs for everything wrong, in gold order, scalar fields
      in ``SCALAR_FIELDS`` order, then ``"line_items"`` if the lines were not all correct
    * ``n_docs`` = number of gold documents

    Report SEPARATELY, never one blended number: a customer who sees "97%" has no idea whether the
    3% is typos in vendor names or wrong totals.
    """
    raise NotImplementedError("exercise 8: evaluate_extraction")


# =========================================================================================
# STAGE 5 -- What will it cost?
# =========================================================================================
# --------------------------------------------------------------------------- exercise 9 ----
def estimate_cost(
    volume: int,
    avg_input_tokens: int,
    avg_output_tokens: int,
    model: str,
    *,
    cached_tokens: int = 0,
    batch: bool = False,
    retry_rate: float = 0.0,
) -> CostEstimate:
    """What will ``volume`` invoices a month cost? The question the customer asks in week one.

    Prices are ``PRICES[model] = (input, output)`` in dollars per MILLION tokens (an unknown model
    -> ``KeyError``).

        per_invoice = ((avg_input_tokens - cached_tokens) * price_in
                       + cached_tokens * price_in * 0.1          # round number: real reads are 5-10%
                       + avg_output_tokens * price_out) / 1_000_000
        per_invoice *= 1 + retry_rate        # re-extractions after truncation or failed checks
        per_invoice *= 0.5 if batch          # the batch API is billed at half price

    ``monthly = per_invoice * volume``. Negative volume, tokens, cached_tokens or retry_rate, or
    ``cached_tokens > avg_input_tokens`` -> ``ValueError``.

    ``cached_tokens`` is the part of the prompt that is the same every time (the system prompt, a
    few examples) -- and only worth caching when that prefix is long enough for the API to cache it.
    """
    raise NotImplementedError("exercise 9: estimate_cost")


# =========================================================================================
# STAGE 6 -- The whole pipeline
# =========================================================================================
# --------------------------------------------------------------------------- exercise 10 ----
def process_document(
    client: Any,
    doc_id: str,
    text: str,
    queue: ReviewQueue,
    *,
    model: str = EXTRACT_MODEL,
) -> ProcessResult:
    """Extract, check, and either accept the invoice or put it in front of a person.

    1. ``doc_id`` already in ``queue.items`` -> ``ValueError`` BEFORE any API call (never pay twice
       for a document)
    2. ``extract_invoice(client, text, model=model)``. If it raises ``ExtractionError``: submit
       ``(doc_id, None, ["extraction_failed"])`` and return a ``ProcessResult`` with status
       ``"review"``, ``invoice=None``, reasons ``["extraction_failed"]`` and cost 0.0
    3. ``reconcile`` the invoice, then ``review_reasons`` -> ``reasons``
    4. ``queue.submit(doc_id, invoice, reasons)``
    5. return ``ProcessResult(doc_id, status, invoice, reasons, cost)`` where status is
       ``"accepted"`` when ``reasons`` is empty and ``"review"`` otherwise, and cost is
       ``cost_usd(call.usage, call.model)``

    Any other exception (an API outage ...) propagates, and the document is NOT in the queue, so
    the caller can simply try it again.
    """
    raise NotImplementedError("exercise 10: process_document")
