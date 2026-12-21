"""Evidence-backed extraction of facts that do not require language-model inference."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal
import re

from backend.api.schemas import LanguageId
from backend.intelligence.intent_rules import IntentDecision, classify_intent, detect_language
from backend.intelligence.normalization import (
    NumericMention,
    find_numeric_mentions,
    has_correction_cue,
    income_amount_mentions,
    normalize_income_details,
)


@dataclass(frozen=True)
class FieldEvidence:
    value: Any
    source: Literal["deterministic", "llm"]
    expression: str | None = None
    requires_confirmation: bool = False


@dataclass(frozen=True)
class DeterministicExtraction:
    fields: dict[str, FieldEvidence]
    conflicts: dict[str, tuple[FieldEvidence, ...]]
    intent_decision: IntentDecision


_LEVEL_WORDS = {
    "one": 1, "first": 1, "two": 2, "second": 2, "three": 3, "third": 3,
    "four": 4, "fourth": 4, "five": 5, "fifth": 5, "six": 6, "sixth": 6, "seventh": 7,
    "seven": 7, "eighth": 8, "eight": 8, "ninth": 9, "nine": 9, "tenth": 10,
    "ten": 10, "eleventh": 11, "eleven": 11, "twelfth": 12, "twelve": 12,
    "दसवीं": 10, "दसवां": 10, "ग्यारहवीं": 11, "ग्यारहवां": 11,
    "बारहवीं": 12, "बारहवां": 12, "नौवीं": 9, "आठवीं": 8, "सातवीं": 7,
}

_EDUCATION_PATTERNS = (
    re.compile(r"\b(?:class|grade|standard|std\.?|कक्षा)\s*(?P<level>\d{1,2}|[a-z]+|[\u0900-\u097f]+)\b", re.IGNORECASE),
    re.compile(r"(?<!\w)(?P<level>\d{1,2})(?:st|nd|rd|th)\s*(?:standard|grade|class|std\.?)?\b", re.IGNORECASE),
    re.compile(r"(?P<level>[\d०-९]{1,2})(?:वीं|वां|वाँ)"),
    re.compile(r"(?<!\w)(?P<level>xii|xi|ix|viii|vii|vi|iv)(?!\w)", re.IGNORECASE),
    re.compile(r"(?P<level>दसवीं|दसवां|ग्यारहवीं|ग्यारहवां|बारहवीं|बारहवां|नौवीं|आठवीं|सातवीं)(?:\s+(?:कक्षा|class))?", re.IGNORECASE),
)
_ROMAN_LEVELS = {"iv": 4, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "xi": 11, "xii": 12}
_COMPLETION_CUE = re.compile(
    r"\b(?:completed|finished|passed|cleared|graduated)\b|पूरा किया|पूरी की|पास किया|उत्तीर्ण",
    re.IGNORECASE,
)
_MARKS_CONTEXT = re.compile(r"marks?|score|प्रतिशत|अंक|number aaye|marks aaye", re.IGNORECASE)

_DOCUMENTS = (
    ("Aadhaar card", re.compile(r"aadhaar(?:\s+card)?|आधार(?:\s+कार्ड)?", re.IGNORECASE)),
    ("marksheet", re.compile(r"mark\s*sheet|marksheet|अंकतालिका|मार्कशीट", re.IGNORECASE)),
    ("admission certificate", re.compile(r"admission certificate|प्रवेश प्रमाण\s*पत्र", re.IGNORECASE)),
    ("income certificate", re.compile(r"income certificate|आय प्रमाण\s*पत्र", re.IGNORECASE)),
    ("birth certificate", re.compile(r"birth certificate|जन्म प्रमाणपत्र", re.IGNORECASE)),
    ("bank passbook", re.compile(r"bank passbook|बैंक पासबुक", re.IGNORECASE)),
    ("school ID", re.compile(r"school\s*(?:id|identity)(?:\s+card)?|विद्यालय पहचान पत्र", re.IGNORECASE)),
    ("residence certificate", re.compile(r"residence certificate|निवास प्रमाणपत्र", re.IGNORECASE)),
    ("certificate", re.compile(r"\bcertificate\b|प्रमाणपत्र", re.IGNORECASE)),
)
_DOCUMENT_CLAUSE_BOUNDARY = re.compile(
    r"[.!?;।,]|\b(?:but|however|whereas|and|lekin|aur)\b|लेकिन|परंतु|मगर|और",
    re.IGNORECASE,
)
_DOCUMENT_NEGATION = re.compile(
    r"\b(?:do not have|don't have|dont have|does not have|not have|not available|lost|without|no|no longer have|no longer keep)\b|"
    r"\b(?:have not|haven't|not yet|never|not) (?:yet )?(?:received|got)\b|nahi mila|नहीं मिला|"
    r"खो गया|खो गई|kho gaya|नहीं है|नहीं है मेरे पास|अब मेरे पास नहीं|अब नहीं|nahi hai|nahin hai|nahi raha|nahi rahi|ab nahi",
    re.IGNORECASE,
)
_DOCUMENT_POSSESSION = re.compile(
    r"\b(?:i have|we have|have|received|got|mil gaya|mil gayi|मिल गया|मिल गई)\b|मेरे पास|हमारे पास|पास है|\b(?:mere paas|hamare paas)\b",
    re.IGNORECASE,
)
_DOCUMENT_EXPIRED = re.compile(
    r"\b(?:expired|has expired|out of date|no longer valid)\b|expire(?:d)? ho (?:gaya|gayi|chuka|chuki)|"
    r"अवधि समाप्त|समाप्त हो गया|समाप्त हो गई|वैध नहीं",
    re.IGNORECASE,
)
_DOCUMENT_PENDING = re.compile(
    r"\b(?:applied for|application.{0,25}(?:pending|submitted)|being (?:made|processed)|in process|under process|pending)\b|"
    r"(?:abhi|filhaal).{0,25}ban raha|ban rahi|apply kar diya|apply kiya|आवेदन किया|बन रहा|बन रही|बनवाने के लिए दिया",
    re.IGNORECASE,
)
_DOCUMENT_UNCERTAIN = re.compile(
    r"\b(?:not sure|don't know|do not know|uncertain|whether).{0,45}(?:valid|expired|certificate|document)\b|"
    r"\bnot sure whether.{0,45}\b(?:valid|still valid)\b|nahi pata.{0,50}valid|पता नहीं.{0,35}(?:सही|वैध)|यकीन नहीं.{0,35}(?:वैध|सही)",
    re.IGNORECASE,
)


def _level_number(raw: str) -> int | None:
    key = raw.casefold().strip().translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    if key.isdigit():
        value = int(key)
        return value if 1 <= value <= 12 else None
    if key in _ROMAN_LEVELS:
        return _ROMAN_LEVELS[key]
    return _LEVEL_WORDS.get(key)


def _education_levels(message: str) -> tuple[list[tuple[int, int, int, str]], list[tuple[int, int, int, str]]]:
    current: list[tuple[int, int, int, str]] = []
    completed: list[tuple[int, int, int, str]] = []
    for pattern in _EDUCATION_PATTERNS:
        for match in pattern.finditer(message):
            number = _level_number(match.group("level"))
            if number is None:
                continue
            before = message[max(0, match.start() - 36):match.start()]
            after = message[match.end():min(len(message), match.end() + 36)]
            before = re.split(r"[,;.!?]|\b(?:and|but|while|currently)\b|और|लेकिन|अभी", before, flags=re.IGNORECASE)[-1]
            after = re.split(r"[,;.!?]|\b(?:and|but|while|currently)\b|और|लेकिन|अभी", after, flags=re.IGNORECASE)[0]
            is_completed = bool(_COMPLETION_CUE.search(before + " " + after))
            # A class ordinal tied to marks denotes a completed examination, not current grade.
            if pattern in {_EDUCATION_PATTERNS[1], _EDUCATION_PATTERNS[2]} and _MARKS_CONTEXT.search(after):
                is_completed = True
            entry = (number, match.start(), match.end(), match.group(0))
            target = completed if is_completed else current
            if not any(item[:3] == entry[:3] for item in target):
                target.append(entry)
    return current, completed


def _add_single_or_conflict(
    fields: dict[str, FieldEvidence],
    conflicts: dict[str, tuple[FieldEvidence, ...]],
    name: str,
    candidates: list[FieldEvidence],
) -> None:
    distinct: list[FieldEvidence] = []
    for candidate in candidates:
        if not any(item.value == candidate.value for item in distinct):
            distinct.append(candidate)
    if len(distinct) == 1:
        fields[name] = distinct[0]
    elif len(distinct) > 1:
        conflicts[name] = tuple(distinct)


def extract_deterministic_facts(message: str) -> DeterministicExtraction:
    """Extract only explicit, context-supported values and retain source evidence."""

    fields: dict[str, FieldEvidence] = {
        "detected_language": FieldEvidence(detect_language(message), "deterministic", message[:120]),
    }
    conflicts: dict[str, tuple[FieldEvidence, ...]] = {}

    beneficiary_patterns = (
        ("son", r"\bmy son\b|मेरा बेटा|मेरा पुत्र|\bmera beta\b|\bmera putra\b"),
        ("daughter", r"\bmy daughter\b|मेरी बेटी|मेरी पुत्री|\bmeri beti\b|\bmeri putri\b"),
        ("child", r"\bmy child\b|मेरा बच्चा|मेरी संतान|\bmera bachcha\b|\bmeri santaan\b"),
    )
    beneficiary_matches = [
        FieldEvidence(value, "deterministic", match.group(0))
        for value, pattern in beneficiary_patterns
        if (match := re.search(pattern, message, re.IGNORECASE))
    ]
    _add_single_or_conflict(fields, conflicts, "beneficiary", beneficiary_matches)

    percentages = [item for item in find_numeric_mentions(message) if item.unit == "percent"]
    marks_correction = len(percentages) == 2 and has_correction_cue(message)
    if marks_correction:
        previous_mark, current_mark = percentages
        fields["marks_percentage"] = FieldEvidence(current_mark.value, "deterministic", current_mark.original_text)
        fields.update({
            "correction_detected": FieldEvidence(True, "deterministic", current_mark.original_text),
            "corrected_field": FieldEvidence("marks_percentage", "deterministic", current_mark.original_text),
            "previous_value": FieldEvidence(previous_mark.original_text, "deterministic", previous_mark.original_text),
            "corrected_value": FieldEvidence(current_mark.original_text, "deterministic", current_mark.original_text),
        })
    else:
        _add_single_or_conflict(fields, conflicts, "marks_percentage", [
            FieldEvidence(item.value, "deterministic", item.original_text, len(percentages) > 1)
            for item in percentages
        ])

    current, completed = _education_levels(message)
    _add_single_or_conflict(fields, conflicts, "education_level", [
        FieldEvidence(f"Class {number}", "deterministic", expression, len(current) > 1)
        for number, _, _, expression in current
    ])
    _add_single_or_conflict(fields, conflicts, "completed_education_level", [
        FieldEvidence(f"Class {number}", "deterministic", expression, len(completed) > 1)
        for number, _, _, expression in completed
    ])

    income = normalize_income_details(message)
    income_mentions = income_amount_mentions(message)
    if income is not None:
        evidence = income.corrected_value_text if income.correction_detected else (
            income_mentions[0].original_text if income_mentions else None
        )
        fields.update({
            "income_amount": FieldEvidence(income.amount, "deterministic", evidence),
            "income_period": FieldEvidence(income.period, "deterministic", evidence) if income.period else None,
            "income_owner": FieldEvidence(income.owner, "deterministic", evidence) if income.owner else None,
            "income_approximate": FieldEvidence(income.approximate, "deterministic", evidence) if income.approximate is not None else None,
        })
        fields = {key: value for key, value in fields.items() if value is not None}
        if income.previous_value_text and income.corrected_value_text:
            if income.correction_detected:
                fields.update({
                    "correction_detected": FieldEvidence(True, "deterministic", income.corrected_value_text),
                    "corrected_field": FieldEvidence("income_amount", "deterministic", income.corrected_value_text),
                })
            fields.update({
                "previous_value": FieldEvidence(income.previous_value_text, "deterministic", income.previous_value_text),
                "corrected_value": FieldEvidence(income.corrected_value_text, "deterministic", income.corrected_value_text),
            })
    elif len(income_mentions) > 1:
        conflicts["income_amount"] = tuple(
            FieldEvidence(item.value, "deterministic", item.original_text, True)
            for item in income_mentions
        )

    document_states, uncertain_documents, contradictions = extract_document_states(message)
    for name in contradictions:
        document_states[name] = "unknown"
        uncertain_documents.append(FieldEvidence(name, "deterministic", message[:200], True))
    document_available = [name for name, state in document_states.items() if state == "available"]
    document_missing = [name for name, state in document_states.items() if state == "missing"]
    if document_states:
        fields["document_states"] = FieldEvidence(document_states, "deterministic", message[:200])
    if document_available:
        fields["available_documents"] = FieldEvidence(
            document_available,
            "deterministic",
            message[:200],
        )
    if document_missing:
        fields["missing_documents"] = FieldEvidence(
            document_missing,
            "deterministic",
            message[:200],
        )
    if uncertain_documents:
        conflicts["document_states"] = tuple(uncertain_documents)

    requested_service = None
    if re.search(r"scholarship|छात्रवृत्ति", message, re.IGNORECASE):
        requested_service = "scholarship"
    elif re.search(r"government scheme|सरकारी योजना|yojana", message, re.IGNORECASE):
        requested_service = "government scheme"
    elif re.search(r"\bapplication\b|आवेदन|\bform\b|फॉर्म", message, re.IGNORECASE):
        requested_service = "application"
    if requested_service:
        fields["requested_service"] = FieldEvidence(requested_service, "deterministic", requested_service)

    correction_detected = bool(fields.get("correction_detected", FieldEvidence(False, "deterministic")).value)
    decision = classify_intent(
        message,
        facts_present=any(name not in {"detected_language", "requested_service"} for name in fields),
        correction_detected=correction_detected,
    )
    fields["intent"] = FieldEvidence(decision.intent, "deterministic", decision.evidence, not decision.decisive)

    if conflicts:
        fields["clarification_required"] = FieldEvidence(True, "deterministic", "conflicting explicit values")
    return DeterministicExtraction(fields, conflicts, decision)


def extract_document_states(message: str, matches=None):
    """Use the same clause rules for general mentions and scoped pack aliases."""
    document_matches = matches
    if matches is None:
        document_matches: list[tuple[str, re.Match[str]]] = []
        specific_spans = [
            match.span()
            for canonical, pattern in _DOCUMENTS if canonical != "certificate"
            for match in pattern.finditer(message)
        ]
        for canonical, pattern in _DOCUMENTS:
            for match in pattern.finditer(message):
                if canonical == "certificate" and any(
                    match.start() < end and start < match.end() for start, end in specific_spans
                ):
                    continue
                document_matches.append((canonical, match))
        document_matches.sort(key=lambda item: item[1].start())
    document_states: dict[str, str] = {}
    uncertain_documents: list[FieldEvidence] = []
    contradictions = {}
    for canonical, match in document_matches:
        preceding = message[:match.start()]
        boundaries = list(_DOCUMENT_CLAUSE_BOUNDARY.finditer(preceding))
        clause_start = boundaries[-1].end() if boundaries else 0
        following = message[match.end():]
        next_boundary = _DOCUMENT_CLAUSE_BOUNDARY.search(following)
        clause_end = match.end() + next_boundary.start() if next_boundary else len(message)
        clause = message[clause_start:clause_end]
        if (re.search(r"\b(?:need to|have to|will|should) (?:get|apply for|obtain)\b", clause, re.I)
                or message[clause_end:clause_end+1] == "?" or
                re.match(r"\s*(?:do i|can i|should i|is my|kya|क्या|which|what)\s", clause, re.I)):
            continue
        nearby = message[max(0, match.start() - 70):min(len(message), match.end() + 70)]
        historical_loss = bool(
            re.search(r"\bhad\b|\bused to have\b|पहले.{0,30}(?:था|थी)", message[max(0, match.start()-65):match.end()+8], re.IGNORECASE)
            and re.search(r"no longer|अब नहीं|nahi raha|nahi rahi|अब मेरे पास नहीं", message[match.end():match.end() + 70], re.IGNORECASE)
        )
        uncertain = bool(_DOCUMENT_UNCERTAIN.search(nearby if len(document_matches) == 1 else clause))
        if uncertain or re.search(r"\b(?:not|haven't|never) (?:yet )?applied\b", clause, re.I):
            state = "unknown"
            uncertain_documents.append(FieldEvidence(canonical, "deterministic", nearby, True))
        elif historical_loss:
            state = "missing"
        elif _DOCUMENT_EXPIRED.search(clause) and not re.search(r"\bnot (?:yet )?expired\b", clause, re.I):
            state = "expired"
        elif _DOCUMENT_PENDING.search(clause):
            state = "pending"
        else:
            local_document_start = match.start() - clause_start

            def cue_distance(cue: re.Match[str]) -> int:
                return min(abs(cue.start() - local_document_start), abs(cue.end() - local_document_start))

            negative_cues = list(_DOCUMENT_NEGATION.finditer(clause))
            positive_cues = list(_DOCUMENT_POSSESSION.finditer(clause))
            nearest_negative = min(negative_cues, key=cue_distance, default=None)
            nearest_positive = min(positive_cues, key=cue_distance, default=None)
            negative_after_document = nearest_negative is not None and (
                nearest_negative.start() >= local_document_start
                and nearest_negative.start() - local_document_start <= 45
                and not any(
                    other_match.start() > match.start()
                    and other_match.start() < clause_start + nearest_negative.start()
                    for other_name, other_match in document_matches
                    if other_name != canonical or other_match.start() != match.start()
                )
            )
            if nearest_negative is not None and (
                nearest_positive is None
                or re.search(r"received|got", nearest_negative[0], re.I)
                or negative_after_document
                or cue_distance(nearest_negative) <= cue_distance(nearest_positive)
            ):
                state = "missing"
            elif nearest_positive is not None:
                state = "available"
            elif re.search(r"\b(?:and|aur)\s*$|और\s*$", message[:clause_start], re.IGNORECASE):
                prior = next(reversed(document_states.values()), "unknown")
                state = prior if prior in {"missing", "available"} else "unknown"
            else:
                state = "unknown"
        previous = document_states.get(canonical)
        if previous and previous != state and "unknown" not in (previous, state) and not has_correction_cue(message):
            contradictions[canonical] = state
            continue
        document_states[canonical] = state
    return document_states, uncertain_documents, contradictions
