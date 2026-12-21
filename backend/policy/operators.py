"""Strict comparisons. Unknown is never coerced to False."""
from datetime import date
from decimal import Decimal, InvalidOperation
import operator
import re

from backend.intelligence.normalization import normalize_indian_number, find_numeric_mentions
from .schemas import ConditionEvaluation, Truth

COMPARE = {"eq": operator.eq, "ne": operator.ne, "lt": operator.lt, "lte": operator.le,
           "gt": operator.gt, "gte": operator.ge}
NUMERIC = {"numeric", "integer", "decimal"}


def unknown(reason, field=""):
    return ConditionEvaluation(truth=Truth.UNKNOWN, reasons=[reason],
        missing_fields=[field] if field and reason == "missing" else [],
        conflicting_fields=[field] if field and reason == "conflict" else [])


def missing(value):
    return value is None or isinstance(value, str) and not value.strip()


def number(value):
    if type(value) not in (int, float, Decimal):
        raise ValueError
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError
    return result


def normalize_number(value, unit=None):
    if isinstance(value, str):
        text = value.strip()
        if re.fullmatch(r"[+-]?\d+(?:\.\d+)?", text):
            return number(Decimal(text))
        parsed = normalize_indian_number(text)
        if not parsed or text.startswith("-"):
            raise ValueError
        if (parsed.unit == "percent" and unit != "percent") or (parsed.unit == "rupees" and unit != "INR_per_year"):
            raise ValueError
        if not any(m.original_text == text for m in find_numeric_mentions(text)):
            raise ValueError
        # Preserve decimal digits when the normalizer identified a scaled amount.
        match = re.fullmatch(r"(\d[\d,]*(?:\.\d+)?)\s*(lakh|lac|लाख|thousand|हज़ार|हजार|hazaar|hazar|k)", text, re.I)
        if match:
            factor = 100000 if match[2].casefold() in {"lakh", "lac", "लाख"} else 1000
            return Decimal(match[1].replace(",", "")) * factor
        return number(parsed.value)
    return number(value)


def typed(value, kind):
    if kind in NUMERIC:
        n = number(value)
        if kind == "integer" and n != n.to_integral_value():
            raise ValueError
        return n
    if kind == "boolean" and type(value) is bool:
        return value
    if kind in {"string", "categorical"} and isinstance(value, str) and value.strip():
        return value
    if kind == "date":
        if type(value) is date:
            return value
        if isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return date.fromisoformat(value)
    raise ValueError


def infer(value):
    return {bool: "boolean", str: "string", date: "date", int: "numeric",
            float: "numeric", Decimal: "numeric"}.get(type(value), "unknown")


def evaluate_operator(op, value, expected=None, *, data_type=None, field="", unit=None, actual_unit=None):
    if op not in (*COMPARE, "between", "in", "exists"):
        return unknown("unsupported_operator", field)
    if actual_unit is not None and unit != actual_unit:
        return unknown("unit_mismatch", field)
    if op == "exists":
        if expected is not None and type(expected) is not bool:
            return unknown("invalid_policy", field)
        if missing(value):
            return unknown("missing", field)
        try:
            typed(value, data_type or infer(value))
        except (ValueError, InvalidOperation):
            return unknown("invalid_input", field)
        return ConditionEvaluation(truth=Truth.FALSE if expected is False else Truth.TRUE)
    items = expected if op in ("in", "between") else [expected]
    if not isinstance(items, (list, tuple)) or not items or (op == "between" and len(items) != 2):
        return unknown("invalid_policy", field)
    kind = data_type or infer(items[0])
    if op not in ("eq", "ne", "in") and kind not in NUMERIC | {"date"}:
        return unknown("unsupported_semantics", field)
    try:
        bounds = [typed(x, kind) for x in items]
        if op == "between" and bounds[0] > bounds[1]:
            return unknown("invalid_policy", field)
    except (ValueError, InvalidOperation):
        return unknown("invalid_policy", field)
    if missing(value):
        return unknown("missing", field)
    try:
        actual = typed(value, kind)
    except (ValueError, InvalidOperation):
        return unknown("invalid_input", field)
    if op == "in":
        matched = actual in bounds
    elif op == "between":
        matched = bounds[0] <= actual <= bounds[1]
    else:
        matched = COMPARE[op](actual, bounds[0])
    return ConditionEvaluation(truth=Truth.TRUE if matched else Truth.FALSE)
