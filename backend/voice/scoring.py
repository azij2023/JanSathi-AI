"""Offline speech measurement. Scoring transformations never change the submitted draft."""
import re
import unicodedata

from backend.intelligence.deterministic_extraction import extract_deterministic_facts
from backend.intelligence.normalization import normalize_indian_number, interpret_income, money_tokens
from backend.intelligence.spoken_numbers import quantities, SCALAR, SCHOOL, scalar, key
from backend.workflow.context import YES, NO
from .roman import roman_hindi

FIELDS = {"beneficiary", "education_level", "previous_exam_level", "marks_percentage",
          "income_amount", "income_period", "income_owner", "student_status"}
INTENTS = {"education_financial_assistance", "official_approval_request"}
_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_LOANS = dict(zip(
    "क्लास इलेवन टेन ट्वेल्व मार्क्स परसेंट इनकम फैमिली सर्टिफिकेट मार्कशीट स्कूल फीस हेल्प प्रूफ".split(),
    "class eleven ten twelve marks percent income family certificate marksheet school fees help proof".split(),
    strict=True))
_NUMBERS = re.compile(rf"(?<!\d,)(?<![\w.\u0900-\u0963])(?:{SCALAR.pattern})(?![.,]\d|[\w\u0900-\u0963])", re.I)


def normalized(text: str) -> str:
    text = unicodedata.normalize("NFC", text).casefold().translate(_DIGITS)
    for token in reversed(list(money_tokens(text))):
        raw = token.original_text
        if token.currency != "INR":
            replacement = f"{token.value} {token.currency.lower()}"
        elif re.search(r"₹|rs\.?|inr|rupees?|रुपये|रुपए|rupaye|/-", raw, re.I):
            replacement = f"{token.value} rupees"
        else:
            replacement = str(token.value)
        text = text[:token.start] + replacement + text[token.end:]
    # Keep punctuation within malformed digit runs visible in the review.
    text = text.replace("$", " USD ").replace("£", " GBP ").replace("€", " EUR ")
    text = re.sub(r"[\u0900-\u0963]+", lambda m: _LOANS.get(m[0], m[0]), text)
    for value, unit, start, end in reversed(list(quantities(text))):
        # Keep the currency unit, including when it is part of the match.
        suffix = " %" if unit == "percent" else ""
        if re.search(r"(?:rupees?|रुपये|रुपए|rupaye)$", text[start:end]):
            suffix = " rupees"
        text = text[:start] + str(value) + suffix + text[end:]
    text = re.sub(r"₹\s*(\d+(?:\.\d+)?)", r"\1 rupees", text)
    text = re.sub(r"\b(?:rupees?|rupaye)\b|रुपये|रुपए", "rupees", text)
    text = _NUMBERS.sub(lambda m: str(scalar(m[0])) if m[0] not in {"do", "saath"} else m[0], text)
    text = re.sub(r"[a-z]+|[\u0900-\u0963]+", lambda m: str(SCHOOL[key(m[0])])
                  if key(m[0]) in SCHOOL and SCHOOL[key(m[0])] >= 5 else m[0], text)
    text = (roman_hindi(text) or text).casefold()
    text = re.sub(r"(?<!\d)\.|\.(?!\d)|(?<!\d),|,(?!\d)|[^\w,.%\u0900-\u097f\u0600-\u06ff]", " ", text)
    return " ".join(text.split())


def distance(a, b):
    previous = list(range(len(b)+1))
    for i, x in enumerate(a, 1):
        current = [i]
        for j, y in enumerate(b, 1):
            current.append(min(previous[j]+1, current[-1]+1, previous[j-1]+(x != y)))
        previous = current
    return previous[-1]


def errors(reference, observed):
    result = {}
    for prefix, left, right in [("", reference, observed),
                                ("normalized_", normalized(reference), normalized(observed))]:
        for unit, a, b in [("wer", left.split(), right.split()), ("cer", left, right)]:
            result[prefix+unit] = [distance(a, b), len(a)]
    return result


def entities(text, short=False):
    fields = {k: v.value for k, v in extract_deterministic_facts(text).fields.items()}
    actual = {k: v for k, v in fields.items() if k in FIELDS}
    actual.update({"doc:"+k: v for k, v in fields.get("document_states", {}).items()})
    if fields.get("intent") in INTENTS:
        actual["intent"] = fields["intent"]
    if fields.get("correction_detected") or fields.get("intent") == "correct_information":
        actual["correction"] = True
    if short:
        reply = text.casefold().strip(" .,?!।")
        if reply in YES | NO:
            actual["answer"] = "yes" if reply in YES else "no"
        elif reply and (n := normalize_indian_number(reply)):
            actual["answer"] = str(n.value)
    return actual


def compare(case, text):
    expected = case["expected"]
    actual = entities(text, "answer" in expected)
    decision = interpret_income(text)
    money = decision.candidate
    return dict(extracted=actual, errors=errors(case["reference"], text),
                normalized=normalized(text), income_status=decision.status,
                candidate=money.amount if money else None, currency=money.currency if money else None,
                mismatches=sorted(k for k in expected.keys() | actual.keys() if expected.get(k) != actual.get(k)))
