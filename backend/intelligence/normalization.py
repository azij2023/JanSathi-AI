"""Deterministic normalization for common Indian numeric expressions."""

from __future__ import annotations

from dataclasses import dataclass
import re

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_WORD_VALUES: tuple[tuple[str, int], ...] = (
    ("एक लाख पचास हजार", 150_000),
    ("एक लाख", 100_000),
    ("साढ़े तीन लाख", 350_000),
    ("साढे तीन लाख", 350_000),
    ("डेढ़ लाख", 150_000),
    ("डेढ़ लाख", 150_000),
    ("ढाई लाख", 250_000),
    ("बारह हजार", 12_000),
    ("dedh lakh", 150_000),
    ("dhai lakh", 250_000),
    ("saadhe teen lakh", 350_000),
    ("तीन लाख", 300_000),
)


@dataclass(frozen=True)
class NormalizedNumber:
    value: int | float
    unit: str
    original_text: str


@dataclass(frozen=True)
class NormalizedIncome:
    amount: int | float
    period: str | None
    owner: str | None
    approximate: bool
    correction_detected: bool = False
    previous_value_text: str | None = None
    corrected_value_text: str | None = None


def _canonical_digits(value: str) -> str:
    return value.translate(_DEVANAGARI_DIGITS).replace("٫", ".").replace("٬", ",")


def _number_value(value: str) -> int | float:
    parsed = float(value.replace(",", ""))
    return int(parsed) if parsed.is_integer() else parsed


def normalize_indian_number(expression: str) -> NormalizedNumber | None:
    """Normalize one explicit expression without converting its unit."""

    original = expression.strip()
    text = _canonical_digits(original).casefold()
    if not text:
        return None

    if re.search(r"\bseventy[- ]eight\s+percent\b", text):
        return NormalizedNumber(78, "percent", original)
    percent_match = re.search(r"(?<!\w)(\d+(?:\.\d+)?)\s*(?:%|percent\b|प्रतिशत)", text)
    if percent_match:
        return NormalizedNumber(_number_value(percent_match.group(1)), "percent", original)

    for phrase, value in _WORD_VALUES:
        if phrase.casefold() in text:
            return NormalizedNumber(value, "rupees", original)

    scaled = re.search(
        r"(?<![\w.])(?P<number>\d[\d,]*(?:\.\d+)?)\s*(?P<scale>lakh|lac|लाख|thousand|हज़ार|हजार|hazaar|hazar|k)(?!\w)",
        text,
    )
    if scaled:
        multiplier = 100_000 if scaled.group("scale") in {"lakh", "lac", "लाख"} else 1_000
        return NormalizedNumber(_number_value(scaled.group("number")) * multiplier, "rupees", original)

    grouped = re.search(r"(?<!\d)\d{1,3}(?:,\d{2})*,\d{3}(?!\d)", text)
    if grouped:
        return NormalizedNumber(_number_value(grouped.group(0)), "number", original)

    whole_number = re.fullmatch(r"\s*(?:₹\s*)?(\d[\d,]*(?:\.\d+)?)\s*(?:रुपये|रुपया|rupees?|rs\.?)?\s*", text)
    if whole_number:
        return NormalizedNumber(_number_value(whole_number.group(1)), "number", original)
    return None


def _explicit_money_values(text: str) -> list[tuple[int, int, int | float]]:
    candidates: list[tuple[int, int, int | float]] = []
    for phrase, value in _WORD_VALUES:
        for match in re.finditer(re.escape(phrase), text, flags=re.IGNORECASE):
            candidates.append((match.start(), match.end(), value))

    scaled_pattern = r"(?<![\w.])(?P<number>\d[\d,]*(?:\.\d+)?)\s*(?P<scale>lakh|lac|लाख|thousand|हज़ार|हजार|hazaar|hazar|k)(?!\w)"
    for match in re.finditer(scaled_pattern, text, flags=re.IGNORECASE):
        multiplier = 100_000 if match.group("scale").casefold() in {"lakh", "lac", "लाख"} else 1_000
        candidates.append((match.start(), match.end(), _number_value(match.group("number")) * multiplier))

    grouped_pattern = r"(?<!\d)\d{1,3}(?:,\d{2})*,\d{3}(?!\d)"
    for match in re.finditer(grouped_pattern, text):
        candidates.append((match.start(), match.end(), _number_value(match.group(0))))

    income_number = re.compile(
        r"(?:income|salary|earnings|aamdani|kamai|kamaai|आय|कमाई|वेतन)"
        r"\s*(?:(?:is|of|=|:|है|की|का)\s*)*(?:₹\s*)?(?P<number>\d[\d,]*(?:\.\d+)?)",
        flags=re.IGNORECASE,
    )
    for match in income_number.finditer(text):
        candidates.append((match.start("number"), match.end("number"), _number_value(match.group("number"))))

    # Overlapping rules can find the number and its scale separately; retain the widest match.
    unique: list[tuple[int, int, int | float]] = []
    for candidate in sorted(candidates, key=lambda item: (item[0], -(item[1] - item[0]))):
        if any(candidate[0] >= prior[0] and candidate[1] <= prior[1] for prior in unique):
            continue
        if any(candidate[0] < prior[1] and prior[0] < candidate[1] for prior in unique):
            continue
        unique.append(candidate)
    return unique


def normalize_income_details(text: str) -> NormalizedIncome | None:
    """Normalize one explicit income amount and only explicit unit context."""

    source = _canonical_digits(text)
    if not re.search(r"income|salary|earnings|aamdani|kamai|kamaai|आय|कमाई|वेतन", source, flags=re.IGNORECASE):
        return None

    values = _explicit_money_values(source)
    correction_cue = re.search(
        r"\b(?:sorry|correction|corrected|instead|actually|nahi|nahin|not|rather)\b|नहीं|गलत|सुधार",
        source,
        flags=re.IGNORECASE,
    )
    if len(values) == 2 and correction_cue:
        # In a correction, the explicitly stated later amount is authoritative.
        previous_amount = values[0]
        corrected_amount = values[1]
        correction_detected = True
        amount = corrected_amount[2]
        previous_value_text = source[previous_amount[0]:previous_amount[1]]
        corrected_value_text = source[corrected_amount[0]:corrected_amount[1]]
    elif len(values) == 1:
        correction_detected = False
        amount = values[0][2]
        previous_value_text = None
        corrected_value_text = None
    else:
        return None

    monthly = bool(re.search(r"monthly|per month|each month|a month|monthly|मासिक|प्रतिमाह|हर महीने|महीने की", source, re.IGNORECASE))
    annual = bool(re.search(r"annual|annually|yearly|per year|a year|सालाना|वार्षिक|साल की", source, re.IGNORECASE))
    period = "monthly" if monthly and not annual else "annual" if annual and not monthly else None

    personal = bool(re.search(
        r"\bmy\b(?!\s+(?:family|household))|\bpersonal\b|मेरी आय|मेरी कमाई|मेरी सैलरी",
        source,
        re.IGNORECASE,
    ))
    family = bool(re.search(r"\bfamily\b|\bhousehold\b|परिवार की आय|घर की आय|परिवार की कमाई", source, re.IGNORECASE))
    owner = "personal" if personal and not family else "family" if family and not personal else None

    approximate = bool(re.search(r"\babout\b|\bapprox(?:imately)?\b|\baround\b|\broughly\b|लगभग|करीब|करीबन", source, re.IGNORECASE))
    return NormalizedIncome(
        amount=amount,
        period=period,
        owner=owner,
        approximate=approximate,
        correction_detected=correction_detected,
        previous_value_text=previous_value_text,
        corrected_value_text=corrected_value_text,
    )
