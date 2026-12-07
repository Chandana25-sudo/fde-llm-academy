"""Engagement 02 -- REFERENCE SOLUTIONS. Try exercises.py yourself first, then compare.

Same public names as exercises.py. Types, prompts, the price table and the field-kind table live in
``invoice_kit.py`` and are not repeated here.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Mapping, Sequence
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from difflib import SequenceMatcher
from html import escape
from pathlib import Path
from typing import Any

# The test fixture loads this file by *path*, so make the sibling given-code module importable.
sys.path.insert(0, str(Path(__file__).resolve().parent))

from invoice_kit import (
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
from pydantic import ValidationError

CENT = Decimal("0.01")


# --------------------------------------------------------------------------- exercise 1 ----
_CURRENCY = re.compile(
    r"[$€£¥]|\b(?:USD|EUR|GBP|CZK|CHF|JPY|CAD|AUD|NOK|SEK|DKK|PLN|Kč|Kc|kr|zł)\b\.?", re.I
)


def parse_amount(text: str | None) -> Decimal | None:
    """Turn the many ways humans (and OCR) write money into an exact ``Decimal``."""
    if text is None or not str(text).strip():
        return None
    s = _CURRENCY.sub("", str(text)).strip()
    negative = False
    if s.startswith("(") and s.endswith(")"):
        negative, s = True, s[1:-1].strip()
    if s[:1] in {"-", "−", "–"}:
        negative, s = True, s[1:].strip()
    elif s[-1:] == "-":
        negative, s = True, s[:-1].strip()
    s = re.sub(r"[\s  '’]", "", s)  # spaces, nbsp, thin space, Swiss apostrophes
    if not s or s in {"—"}:
        return None  # an empty table cell
    if not re.fullmatch(r"[0-9OolI.,]+", s) or not re.search(r"[0-9OolI]", s):
        raise ValueError(f"not an amount: {text!r}")
    s = s.translate(str.maketrans("OolI", "0011"))  # OCR confusables, only in numeric context

    if "." in s and "," in s:
        decimal_sep = "." if s.rfind(".") > s.rfind(",") else ","
        thousands_sep = "," if decimal_sep == "." else "."
        s = s.replace(thousands_sep, "").replace(decimal_sep, ".")
    elif "." in s or "," in s:
        sep = "." if "." in s else ","
        if s.count(sep) > 1:
            s = s.replace(sep, "")  # 1.234.567
        else:
            before, after = s.split(sep)
            looks_thousands = len(after) == 3 and 1 <= len(before) <= 3 and before != "0"
            s = before + after if looks_thousands else before + "." + after
    try:
        value = Decimal(s)
    except InvalidOperation as exc:
        raise ValueError(f"not an amount: {text!r}") from exc
    return -value if negative else value


# --------------------------------------------------------------------------- exercise 2 ----
def reconcile(invoice: Invoice, *, tolerance: Decimal = MONEY_TOLERANCE) -> Reconciliation:
    """Do the numbers on the invoice add up? Decimal arithmetic, never floats."""
    issues: list[str] = []

    def amount(text: str | None, label: str) -> Decimal | None:
        try:
            return parse_amount(text)
        except ValueError:
            issues.append(f"bad_amount:{label}")
            return None

    line_total = Decimal(0)
    all_lines_ok = True
    for n, item in enumerate(invoice.line_items, start=1):
        value = amount(item.amount, f"line_{n}")
        if value is None:
            all_lines_ok = False
            continue
        line_total += value
        try:
            qty, unit = parse_amount(item.quantity), parse_amount(item.unit_price)
        except ValueError:
            qty = unit = None
        if qty is not None and unit is not None:
            expected = (qty * unit).quantize(CENT, rounding=ROUND_HALF_UP)
            if abs(expected - value) > tolerance:
                issues.append(f"line_math:line_{n}")

    computed = line_total if invoice.line_items and all_lines_ok else None
    subtotal = amount(invoice.subtotal, "subtotal")
    tax = amount(invoice.tax, "tax")
    total = amount(invoice.total, "total")

    if subtotal is not None and computed is not None and abs(computed - subtotal) > tolerance:
        issues.append("subtotal_mismatch")
    base = subtotal if subtotal is not None else computed
    if (
        total is not None
        and base is not None
        and abs(base + (tax or Decimal(0)) - total) > tolerance
    ):
        issues.append("total_mismatch")
    return Reconciliation(ok=not issues, issues=issues, computed_subtotal=computed)


# --------------------------------------------------------------------------- exercise 3 ----
def extract_invoice(
    client: Any,
    text: str,
    *,
    model: str = EXTRACT_MODEL,
    max_tokens: int = 4096,
) -> LLMCall[Invoice]:
    """OCR text in, validated ``Invoice`` out. Retries ONCE with a bigger budget on truncation."""
    # escape < > & so a vendor cannot close our <invoice> block and write instructions after it
    content = f"<invoice>\n{escape(text, quote=False)}\n</invoice>"
    budget = max_tokens
    for attempt in (1, 2):
        try:
            response = client.messages.parse(
                model=model,
                max_tokens=budget,
                system=EXTRACT_SYSTEM,
                messages=[{"role": "user", "content": content}],
                output_format=Invoice,
                output_config={"effort": "low"},
            )
        except ValidationError as exc:
            # A long invoice cut off by max_tokens is truncated JSON, i.e. a ValidationError.
            if attempt == 2:
                raise ExtractionError(
                    "output never matched the Invoice schema (2 attempts)"
                ) from exc
            budget *= 2
            continue
        invoice = response.parsed_output
        if invoice is not None:
            return LLMCall(invoice, response.usage, model)
        if response.stop_reason == "max_tokens" and attempt == 1:
            budget *= 2
            continue
        raise ExtractionError(f"no parsed output (stop_reason={response.stop_reason!r})")
    raise AssertionError("unreachable")  # pragma: no cover


# --------------------------------------------------------------------------- exercise 4 ----
_REQUIRED = ("vendor_name", "invoice_number", "invoice_date", "currency", "total")


def _valid_iso(value: str) -> date | None:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value.strip()):
        return None
    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None


def review_reasons(
    invoice: Invoice, recon: Reconciliation, *, high_value: Decimal = Decimal("10000")
) -> list[str]:
    """Why a person must look at this invoice. ``[]`` means straight-through processing."""
    reasons: list[str] = []
    for name in _REQUIRED:
        value = getattr(invoice, name)
        if value is None or not value.strip():
            reasons.append(f"missing:{name}")
    for name in dict.fromkeys(invoice.uncertain_fields):  # de-duplicated, order kept
        if name in CRITICAL_FIELDS:
            reasons.append(f"model_uncertain:{name}")
    reasons += [f"arith:{issue}" for issue in recon.issues]

    parsed: dict[str, date] = {}
    for name in ("invoice_date", "due_date"):
        value = getattr(invoice, name)
        if value is None:
            continue
        day = _valid_iso(value)
        if day is None:
            reasons.append(f"invalid_date:{name}")
        else:
            parsed[name] = day
    if len(parsed) == 2 and parsed["due_date"] < parsed["invoice_date"]:
        reasons.append("due_before_invoice")

    if not invoice.line_items:
        reasons.append("no_line_items")
    try:
        total = parse_amount(invoice.total)
    except ValueError:
        total = None  # already reported as arith:bad_amount:total
    if total is not None and abs(total) >= high_value:
        reasons.append("high_value")
    return reasons


# --------------------------------------------------------------------------- exercise 5 ----
class ReviewQueue:
    """Where uncertain invoices wait for a person, and where accepted ones are recorded."""

    def __init__(self) -> None:
        self.items: dict[str, ReviewItem] = {}

    def submit(self, doc_id: str, invoice: Invoice | None, reasons: list[str]) -> ReviewItem:
        if doc_id in self.items:
            raise ValueError(f"{doc_id} was already submitted")
        if invoice is None and not reasons:
            raise ValueError("an invoice that failed extraction needs a reason")
        status = "pending" if reasons else "auto_accepted"
        item = ReviewItem(doc_id, invoice, list(reasons), status)
        self.items[doc_id] = item
        return item

    def next_for_review(self) -> ReviewItem | None:
        pending = [i for i in self.items.values() if i.status == "pending"]
        if not pending:
            return None
        return min(pending, key=lambda i: (-len(i.reasons), i.doc_id))  # worst first

    def resolve(self, doc_id: str, corrected: Invoice, reviewer: str) -> ReviewItem:
        item = self.items[doc_id]  # KeyError for an unknown id
        if not reviewer.strip():
            raise ValueError("a reviewer name is required (audit trail)")
        if item.status != "pending":
            raise ValueError(f"{doc_id} is {item.status}, not pending")
        item.status, item.corrected, item.reviewer = "reviewed", corrected, reviewer
        return item

    def final_invoice(self, doc_id: str) -> Invoice:
        item = self.items[doc_id]
        if item.status == "reviewed":
            assert item.corrected is not None
            return item.corrected
        if item.status == "auto_accepted":
            assert item.invoice is not None
            return item.invoice
        raise ValueError(f"{doc_id} is still pending review")

    def stats(self) -> dict[str, float]:
        counts = {"auto_accepted": 0, "pending": 0, "reviewed": 0}
        for item in self.items.values():
            counts[item.status] += 1
        total = len(self.items)
        return {
            "total": total,
            **counts,
            "auto_rate": counts["auto_accepted"] / total if total else 0.0,
        }


# --------------------------------------------------------------------------- exercise 6 ----
_LEGAL_SUFFIXES = frozenset(
    {
        "inc",
        "llc",
        "ltd",
        "gmbh",
        "co",
        "corp",
        "sro",
        "plc",
        "ag",
        "bv",
        "sa",
        "limited",
        "company",
    }
)


def _normalise_name(text: str) -> str:
    cleaned = text.casefold().replace("&", " and ").replace(".", "").replace("'", "")
    parts = re.findall(r"\w+", cleaned)
    while len(parts) > 1 and parts[-1] in _LEGAL_SUFFIXES:
        parts.pop()  # "Kestrel Freight GmbH" and "Kestrel Freight" are the same vendor
    return "".join(parts)


def similarity(a: str, b: str) -> float:
    """0.0 to 1.0: how alike two company names or descriptions are."""
    na, nb = _normalise_name(a), _normalise_name(b)
    if not na and not nb:
        return 1.0
    if not na or not nb:
        return 0.0
    return SequenceMatcher(None, na, nb).ratio()


# --------------------------------------------------------------------------- exercise 7 ----
def _numbers_close(a: str, b: str) -> bool:
    try:
        x, y = parse_amount(a), parse_amount(b)
    except ValueError:
        return False
    return x is not None and y is not None and abs(x - y) <= MONEY_TOLERANCE


def field_matches(field: str, gold: str | None, pred: str | None) -> bool:
    """Is the predicted value correct, judged the way THIS field should be judged?"""
    kind = FIELD_KINDS[field]  # KeyError for a field we do not know
    if gold is None and pred is None:
        return True
    if gold is None or pred is None:
        return False
    if kind == "exact":
        return gold.strip() == pred.strip()
    if kind == "numeric":
        return _numbers_close(gold, pred)
    return similarity(gold, pred) >= FUZZY_THRESHOLD


# --------------------------------------------------------------------------- exercise 8 ----
def _matched_lines(gold: Sequence[LineItem], pred: Sequence[LineItem]) -> int:
    used: set[int] = set()
    hits = 0
    for g in gold:
        for i, p in enumerate(pred):
            if i in used:
                continue
            if (
                _numbers_close(g.amount, p.amount)
                and similarity(g.description, p.description) >= LINE_DESC_THRESHOLD
            ):
                used.add(i)
                hits += 1
                break
    return hits


def evaluate_extraction(
    gold: Mapping[str, Invoice], pred: Mapping[str, Invoice | None]
) -> FieldReport:
    """Field-level scores of predictions against gold extractions."""
    if not gold:
        raise ValueError("no gold documents to evaluate against")
    correct = dict.fromkeys(SCALAR_FIELDS, 0)
    mismatches: list[tuple[str, str]] = []
    failed: list[str] = []
    exact_docs = tp = gold_lines = pred_lines = 0

    for doc_id, g in gold.items():
        p = pred.get(doc_id)
        if p is None:
            failed.append(doc_id)
        wrong = False
        for name in SCALAR_FIELDS:
            if p is not None and field_matches(name, getattr(g, name), getattr(p, name)):
                correct[name] += 1
            else:
                mismatches.append((doc_id, name))
                wrong = True
        hits = _matched_lines(g.line_items, p.line_items) if p is not None else 0
        tp += hits
        gold_lines += len(g.line_items)
        pred_lines += len(p.line_items) if p is not None else 0
        if p is None or not (hits == len(g.line_items) == len(p.line_items)):
            mismatches.append((doc_id, "line_items"))
            wrong = True
        exact_docs += not wrong

    n = len(gold)
    return FieldReport(
        n_docs=n,
        field_accuracy={name: (correct[name] / n if n else 0.0) for name in SCALAR_FIELDS},
        doc_exact_rate=exact_docs / n if n else 0.0,
        line_precision=tp / pred_lines if pred_lines else 0.0,
        line_recall=tp / gold_lines if gold_lines else 0.0,
        failed=failed,
        mismatches=mismatches,
    )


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
    """What will ``volume`` invoices a month cost? The question the customer asks in week one."""
    if min(volume, avg_input_tokens, avg_output_tokens, cached_tokens) < 0 or retry_rate < 0:
        raise ValueError("volume, token counts and retry_rate must not be negative")
    if cached_tokens > avg_input_tokens:
        raise ValueError("cached_tokens cannot exceed avg_input_tokens")
    price_in, price_out = PRICES[model]  # KeyError for an unknown model
    per_invoice = (
        (avg_input_tokens - cached_tokens) * price_in
        + cached_tokens * price_in * 0.1  # round number: real cache reads are 5-10% (module 12)
        + avg_output_tokens * price_out
    ) / 1_000_000
    per_invoice *= 1 + retry_rate
    if batch:
        per_invoice *= 0.5  # the batch API is billed at half price
    return CostEstimate(per_invoice=per_invoice, monthly=per_invoice * volume)


# --------------------------------------------------------------------------- exercise 10 ----
def process_document(
    client: Any,
    doc_id: str,
    text: str,
    queue: ReviewQueue,
    *,
    model: str = EXTRACT_MODEL,
) -> ProcessResult:
    """Extract, check, and either accept the invoice or put it in front of a person."""
    if doc_id in queue.items:
        raise ValueError(f"{doc_id} was already processed")  # never pay twice for a document
    try:
        call = extract_invoice(client, text, model=model)
    except ExtractionError:
        queue.submit(doc_id, None, ["extraction_failed"])  # a person keys it in by hand
        return ProcessResult(doc_id, "review", None, ["extraction_failed"], 0.0)
    invoice = call.value
    reasons = review_reasons(invoice, reconcile(invoice))
    queue.submit(doc_id, invoice, reasons)
    status = "review" if reasons else "accepted"
    return ProcessResult(doc_id, status, invoice, reasons, cost_usd(call.usage, call.model))
