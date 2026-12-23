"""Evidence-backed extraction of facts that do not require language-model inference."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal
import re

from backend.api.schemas import LanguageId
from backend.intelligence.intent_rules import IntentDecision, classify_intent, detect_language
from .spoken_numbers import SCHOOL, VALUES, choices, key as word_key
from .semantics import Percentage, RESULTS, beneficiaries, clause, higher_education, percentages
from backend.intelligence.normalization import (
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
    percentages: tuple[Percentage, ...] = ()


_LEVEL_WORDS = {
    "one": 1, "first": 1, "two": 2, "second": 2, "three": 3, "third": 3,
    "four": 4, "fourth": 4, "five": 5, "fifth": 5, "six": 6, "sixth": 6, "seventh": 7,
    "seven": 7, "eighth": 8, "eight": 8, "ninth": 9, "nine": 9, "tenth": 10,
    "ten": 10, "eleventh": 11, "eleven": 11, "twelfth": 12, "twelve": 12,
    "वन": 1, "टू": 2, "थ्री": 3, "फोर": 4, "फाइव": 5, "सिक्स": 6,
    "सेवन": 7, "एट": 8, "नाइन": 9, "टेन": 10, "इलेवन": 11, "ट्वेल्व": 12,
    "दसवीं": 10, "दसवां": 10, "ग्यारहवीं": 11, "ग्यारहवां": 11,
    "बारहवीं": 12, "बारहवां": 12, "नौवीं": 9, "आठवीं": 8, "सातवीं": 7,
}

_EDUCATION_PATTERNS = (
    re.compile(r"(?<!\w)(?:class|grade|standard|std\.?|कक्षा|क्लास|kaksha)\s*(?P<level>\d{1,2}|[a-z]+|[\u0900-\u0963]+)(?![\w\u0900-\u0963])", re.I),
    re.compile(r"(?<!\w)(?P<level>\d{1,2})(?:st|nd|rd|th)\s*(?:standard|grade|class|std\.?)?\b", re.IGNORECASE),
    re.compile(r"(?P<level>[\d०-९]{1,2})(?:वीं|वां|वाँ)"),
    re.compile(r"(?<!\w)(?P<level>xii|xi|ix|viii|vii|vi|iv)(?!\w)", re.IGNORECASE),
    re.compile(rf"(?<![\w\u0900-\u0963])(?P<level>{choices(SCHOOL)})(?![\w\u0900-\u0963])(?:\s+(?:कक्षा|class|kaksha))?", re.I),
    re.compile(r"\b(?P<level>first|second|third|fourth|fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth)\s+(?:class|grade|standard)\b", re.I),
)
_ROMAN_LEVELS = {"iv": 4, "vi": 6, "vii": 7, "viii": 8, "ix": 9, "xi": 11, "xii": 12}
_COMPLETION_CUE = re.compile(
    r"\b(?:completed|finished|passed|cleared|graduated)\b|पूरा किया|पूरी की|पास (?:किया|की|हुआ|हुई)|pass (?:ki|kar)|उत्तीर्ण",
    re.IGNORECASE,
)


INCOME_PROOF_ALIASES = ("income ka certificate", "aay certificate", "aay ka certificate",
                        "aay pramaan patra", "aay praman patra", "aae pramaan patra", "aae praman patra")
_DOCUMENTS = (
    ("identity proof", re.compile(r"\bidentity proof\b|पहचान प्रमाण|आइडेंटिटी प्रूफ़?", re.I)),
    ("Aadhaar card", re.compile(r"aadhaar(?:\s+card)?|आधार(?:\s+कार्ड)?", re.IGNORECASE)),
    ("marksheet", re.compile(r"mark\s*sheet|marksheet|अंकतालिका|मार्क\s*शीट", re.IGNORECASE)),
    ("admission certificate", re.compile(r"admission certificate|प्रवेश प्रमाण\s*पत्र", re.IGNORECASE)),
    ("income certificate", re.compile(r"\b(?:" + "|".join(INCOME_PROOF_ALIASES) + r")\b|income certificate|आय प्रमाण\s*पत्र|इनकम\s+सर्टिफ़?िकेट", re.IGNORECASE)),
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
    r"\b(?:i have|we have|have|received|got|mil gaya|mil gayi)\b|मिल गया|मिल गई|मेरे पास|हमारे पास|पास है|\b(?:mere paas|hamare paas)\b",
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
    value = _LEVEL_WORDS.get(key) or SCHOOL.get(word_key(key)) or VALUES.get(word_key(key))
    return value if value in range(1, 13) else None


def _education_levels(message: str, observations):
    levels = {"education_level": [], "completed_education_level": [], "previous_exam_level": []}
    spans = []
    for pattern in _EDUCATION_PATTERNS:
        for match in pattern.finditer(message):
            number = _level_number(match["level"])
            if number is None or any(match.start() < end and start < match.end() for start, end in spans):
                continue
            if re.match(r"[- ]*(?:year|yr|sem|साल|सेमेस्टर|वर्ष|century|jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)",
                        message[match.end():], re.I):
                continue
            # Common temporal words such as पहले are not school evidence.
            if number <= 4 and word_key(match["level"]) in SCHOOL and not re.search(
                    r"class|kaksha|कक्षा|पढ़|padht|grade|standard|में|mein", match[0] + message[match.end():match.end()+12], re.I):
                continue
            spans.append(match.span())
            left, right = clause(message, *match.span())
            context = left + " " + right
            if re.search(r"\bnot\s*$", left, re.I) or re.match(r"\s*(?:mein\s+|में\s+)?(?:nahin?|नहीं)", right, re.I):
                continue
            value = FieldEvidence(f"Class {number}", "deterministic", match[0])
            if re.search(r"\b(?:wants?|plans?|hopes?) to (?:join|enter|study in)\b|"
                         r"join karna chaht|प्रवेश लेना चाह", context, re.I):
                levels.setdefault("intended_education_level", []).append(value)
                continue
            if (re.search(r"\bwas in\b|last year|पिछले साल|pich+h?le saal", context, re.I)
                    and not re.search(r"exam|score|marks|passed|completed|%|प्रतिशत|percent|pratishat", context, re.I)):
                levels.setdefault("previous_class", []).append(value)
                continue
            completed = _COMPLETION_CUE.search(context)
            current = (re.search(r"stud(?:y|ies)|currently|enrolled|पढ़|padht|अभी", context, re.I)
                       or re.search(r"\b(?:is|am|are) in\s*$", left, re.I)
                       or re.match(r"\s*(?:mein hai|में है)", right, re.I))
            exam = not current and (re.search(
                r"previous (?:exam|class)|last exam|exam (?:was|in)|पिछली परीक्षा|pichhli exam", context, re.I) or any(p.kind in RESULTS and
                match.start()-len(left) <= p.mention.start < match.end()+len(right) for p in observations))
            if not current and not completed and re.search(r"target|want to|लाना|lana hai", context, re.I):
                continue
            if completed:
                levels["completed_education_level"].append(value)
            if exam:
                levels["previous_exam_level"].append(value)
            if not completed and not exam:
                levels["education_level"].append(value)
    return levels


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

    observations = percentages(message)
    results = [p for p in observations if p.kind in RESULTS]
    superseded = next((p for p in observations if p.kind == "superseded"), None)
    if superseded and results:
        updated = results[0].mention.original_text
        fields.update({
            "correction_detected": FieldEvidence(True, "deterministic", updated),
            "corrected_field": FieldEvidence("marks_percentage", "deterministic", updated),
            "previous_value": FieldEvidence(superseded.mention.original_text, "deterministic", superseded.expression),
            "corrected_value": FieldEvidence(updated, "deterministic", updated),
        })
    levels = _education_levels(message, observations)
    for key, pattern, low, high in (
        ("age", r"(?<![\w.+-])(\d{1,3})\s+(?:years? old|साल (?:का|की)|saal (?:ki|ka))", 1, 120),
        ("cgpa", r"(?<![\w.+-])(\d{1,2}(?:\.\d+)?)\s*cgpa\b", 0, 10),
    ):
        for match in re.finditer(pattern, message, re.I):
            value = int(match[1]) if key == "age" else float(match[1])
            if low <= value <= high and not re.search(
                    r"target|aim|goal|want|minimum|लक्ष्य|chahiye|\bnot\b", " ".join(clause(message, *match.span())), re.I):
                levels.setdefault(key, []).append(FieldEvidence(value, "deterministic", match[0]))
    for key, value, phrase in higher_education(message):
        levels.setdefault(key, []).append(FieldEvidence(value, "deterministic", phrase))
    relations = beneficiaries(message, any(levels.get(k) for k in (
        "education_level", "education_stage", "course", "semester", "student_status")))
    _add_single_or_conflict(fields, conflicts, "beneficiary", [
        FieldEvidence(value, "deterministic", phrase) for value, phrase in relations
    ])
    if "beneficiary" not in conflicts:
        for key, candidates in levels.items():
            if len(candidates) > 1 and re.search(r"\b(?:actually|i meant|correction)\b|सुधार|बल्कि", message, re.I):
                if re.search(r"\b(?:instead of|rather than)\b", message, re.I):
                    candidates = candidates[:1]
                elif not re.search(r"\b(?:or|ya)\b| या ", message, re.I):
                    candidates = candidates[-1:]
            _add_single_or_conflict(fields, conflicts, key, candidates)
        # The historical extraction API also called an exam class "completed".
        # Keep its alias for older consumers, never assert completion in session memory.
        if "previous_exam_level" in fields and not levels["completed_education_level"]:
            exam = fields["previous_exam_level"]
            fields["completed_education_level"] = FieldEvidence(exam.value, "deterministic", exam.expression, True)
        _add_single_or_conflict(fields, conflicts, "marks_percentage", [
            FieldEvidence(p.mention.value, "deterministic", p.expression, p.kind == "reported") for p in results
        ])
        # Preserve the compact academic fragment as an unconfirmed extraction candidate only.
        if (len(observations) == 1 and observations[0].kind == "ambiguous" and "education_level" in fields
                and observations[0].expression == observations[0].mention.original_text):
            p = observations[0]
            fields["marks_percentage"] = FieldEvidence(p.mention.value, "deterministic", p.expression, True)
    if "education_level" in fields and has_correction_cue(message) and re.search(
            r"(?:mein|में)\s+(?:nahin?|नहीं)|^(?:nahin?|नहीं)[, ]", message, re.I):
        fields["correction_detected"] = FieldEvidence(True, "deterministic", fields["education_level"].expression)
        fields["corrected_field"] = FieldEvidence("education_level", "deterministic", fields["education_level"].expression)

    income_mentions = income_amount_mentions(message)
    income = normalize_income_details(message, mentions=income_mentions)
    if income is not None:
        evidence = income.corrected_value_text or (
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
    if decision.intent == "unknown":
        if any(p.kind in {"ambiguous", "invalid"} for p in observations):
            if "education_level" not in fields:
                decision = IntentDecision("clarification", True, "percentage context needed")
        elif observations or any(k in fields for k in (*levels, "income_amount", "beneficiary")):
            decision = IntentDecision("provide_information", True, "explicit contextual fact")
    fields["intent"] = FieldEvidence(decision.intent, "deterministic", decision.evidence, not decision.decisive)

    if conflicts:
        fields["clarification_required"] = FieldEvidence(True, "deterministic", "conflicting explicit values")
    return DeterministicExtraction(fields, conflicts, decision, observations)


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
        # Resolve a following pronoun only for a single named proof and an
        # explicit, affirmative receipt. A future or negated receipt is unsafe.
        received_now = len(document_matches) == 1 and re.fullmatch(
            r"\s*(?:lekin ab mil gay[ai](?: hai)?|लेकिन अब मिल ग[यई]ा?(?: है)?|but now i (?:have|got) it)[.!। ]*",
            message[clause_end:], re.I)
        expired_now = len(document_matches)==1 and re.fullmatch(
            r"\s*lekin (?:ab )?expire ho gaya(?: hai)?[.। ]*",message[clause_end:],re.I)
        if expired_now and not uncertain:
            state = "expired"
        elif received_now and not uncertain:
            state = "available"
        elif uncertain or re.search(r"\b(?:not|haven't|never) (?:yet )?applied\b", clause, re.I):
            state = "unknown"
            uncertain_documents.append(FieldEvidence(canonical, "deterministic", nearby, True))
        elif historical_loss or re.match(r"\s+(?:is|was reported as) missing\b", message[match.end():clause_end], re.I):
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
            elif (document_states and re.search(r"mere paas [^.!?]{1,60}nahin? hain? lekin\s*$", preceding, re.I)
                  and not clause[:local_document_start].strip()
                  and re.fullmatch(r"\s*hain?\s*", message[match.end():clause_end], re.I)):
                state = "available"
            elif (document_states and re.search(r"(?:मेरे|हमारे) पास [^।.!?]{1,60}नहीं है लेकिन\s*$", preceding)
                  and not clause[:local_document_start].strip()
                  and re.fullmatch(r"\s*है\s*", message[match.end():clause_end])):
                state = "available"
            elif nearest_positive is not None:
                state = "available"
            elif (re.search(r"\b(?:and|aur)\s*$|और\s*$", message[:clause_start], re.IGNORECASE)
                  or (message[clause_start-1:clause_start] == "," and not clause[:local_document_start].strip()
                      and any(previous.end() == clause_start-1 for _, previous in document_matches))):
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
