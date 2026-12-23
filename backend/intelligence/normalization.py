"""Loss-aware normalization for common Indian numeric expressions."""

from __future__ import annotations

from dataclasses import dataclass
import re

from decimal import Decimal
from .spoken_numbers import SCALAR, quantities, scalar, _SCALE

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

@dataclass(frozen=True)
class NumericMention:
    value: int | float
    unit: str
    start: int
    end: int
    original_text: str
    currency: str = "INR"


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
    approximate: bool | None
    correction_detected: bool = False
    previous_value_text: str | None = None
    corrected_value_text: str | None = None
    currency: str = "INR"
    expression: str = ""


@dataclass(frozen=True)
class IncomeDecision:
    status: str
    candidate: NormalizedIncome | None = None

    @property
    def requires_clarification(self):
        return self.status not in {"valid", "absent"}


def _canonical_digits(value: str) -> str:
    return value.translate(_DEVANAGARI_DIGITS).replace("٫", ".").replace("٬", ",")


_MARKER = r"(?:₹|INR|Rs\.?|rupees?|रुपये|रुपया|रुपए|rupaye|rupaya|/-|\$|USD|dollars?|£|GBP|pounds?|€|EUR|euros?)"
_MONEY = re.compile(
    rf"(?<![\w.\u0900-\u0963])(?<!\d,)(?P<pre>(?:{_MARKER}\s*){{0,2}})"
    rf"(?P<value>{SCALAR.pattern})(?:\s*(?P<scale>{_SCALE}))?"
    rf"(?P<post>(?:\s*{_MARKER}){{0,2}})(?![\w\u0900-\u0963]|[.,]\d)", re.I)


def money_tokens(text):
    """Consume complete tokens, including markers, before contextual filtering."""
    source = _canonical_digits(text)
    pending = None
    if len(source) > 4000:
        return
    for match in _MONEY.finditer(source):
        start, end = match.span()
        raw, scale = match["value"], (match["scale"] or "").lower()
        markers = re.findall(_MARKER, match["pre"]+" "+match["post"], re.I)
        if not (markers or scale or raw[0].isdigit() or raw.lower() in {"zero","शून्य","जीरो","ज़ीरो"} or " hundred" in raw.lower()):
            continue
        if (re.search(r"[-+−/]\s*$|\d[,.]\s*$|\d\s+$", source[:start])
                or re.match(r"\s*(?:[.,]\s*\d|[-/]\s*\d)", source[end:]) or (not scale and re.match(r"\s+\d",source[end:]))
                or len(raw) > 80 or re.search(r"\d{13}|\.\d{3}", raw)):
            continue
        currencies = {"USD" if re.fullmatch(r"\$|usd|dollars?", m, re.I) else
                      "GBP" if re.fullmatch("£|gbp|pounds?", m, re.I) else
                      "EUR" if re.fullmatch("€|eur|euros?", m, re.I) else "INR" for m in markers}
        power = (10_000_000 if re.fullmatch("crores?|करोड़|करोड|karod", scale) else
                 100_000 if re.fullmatch("laakhs?|lakhs?|lacs?|लाख", scale) else 100 if scale == "hundred" else 1000 if scale else 1)
        value = (Decimal(raw.replace(",", "")) if re.fullmatch(r"[\d,.]+",raw)
                 else Decimal(str(scalar(raw)))) * power
        if pending:
            prev, left, right, old_scale, old_codes, marked = pending
            if power < old_scale and value < old_scale and not source[right:start].strip():
                value += prev
                start = left
                currencies |= old_codes
            else:
                yield _token(text, *pending)
        pending = value, start, end, power, currencies, bool(markers or scale)
    if pending:
        yield _token(text, *pending)


def _token(text, value, start, end, scale, currencies, marked):
    amount = int(value) if value == int(value) else float(value)
    code = "conflict" if len(currencies) > 1 else next(iter(currencies), "INR")
    return NumericMention(amount, "rupees" if marked else "number", start, end, text[start:end], code)


def _deduplicate_mentions(mentions: list[NumericMention]) -> list[NumericMention]:
    selected: list[NumericMention] = []
    for mention in sorted(mentions, key=lambda item: (item.start, -(item.end - item.start))):
        overlaps = [
            existing for existing in selected
            if mention.start < existing.end and existing.start < mention.end
        ]
        if not overlaps:
            selected.append(mention)
        elif any(mention.end - mention.start > item.end - item.start for item in overlaps):
            selected = [item for item in selected if item not in overlaps]
            selected.append(mention)
    return sorted(selected, key=lambda item: item.start)


def find_numeric_mentions(text: str) -> list[NumericMention]:
    """Find explicitly marked percentages and Indian currency amounts."""

    source = _canonical_digits(text)
    mentions: list[NumericMention] = []

    # Preserve the whole ratio as a single item. Academic scope is checked
    # separately in semantics, just as for a literal percentage.
    for match in re.finditer(
            r"(?<![\w.,+/-])(\d{1,5})\s+(?:marks?\s+)?out of\s+(\d{1,5})(?!\w|[.,]\d|%|/)", source, re.I):
        obtained, total = map(int, match.groups())
        if total and obtained <= total:
            mentions.append(NumericMention(100 * obtained / total, "percent", *match.span(), text[slice(*match.span())]))

    for value, unit, start, end in quantities(source):
        if unit != "percent":
            continue
        mentions.append(NumericMention(value, unit, start, end, text[start:end]))

    mentions.extend(n for n in money_tokens(text) if n.unit == "rupees" or "," in n.original_text)

    return _deduplicate_mentions(mentions)


def normalize_indian_number(expression: str) -> NormalizedNumber | None:
    """Normalize one explicit number; multiple values remain ambiguous."""

    source = expression.strip()
    if not source or len(source) > 200:
        return None
    if re.search(r"\.\d{3}|\d{13}", source):
        return None
    if SCALAR.fullmatch(_canonical_digits(source)):
        return NormalizedNumber(scalar(_canonical_digits(source)), "number", source)
    mentions = find_numeric_mentions(source)
    if len(mentions) != 1 or mentions[0].currency != "INR" or mentions[0].original_text != source:
        return None
    mention = mentions[0]
    return NormalizedNumber(mention.value, mention.unit, source)


_INCOME_ANCHOR = re.compile(
    r"\b(?:income|salary|earnings|earns?|aamdani|aamdanee|kamai|kamaai|aay)\b(?!\s+(?:(?:ka )?certificate|pramaa?n patra))"
    r"|(?<![\wा-ौ])इनकम(?![\wा-ौ]|\s*(?:सर्टि|प्रमाण|certificate|टैक्स|tax))"
    r"|(?<![\wा-ौ])आय(?![\wा-ौ]|\s+प्रमाण)|आमदनी|कमाई|वेतन|कमाता|कमाती", re.I,
)
# Consume a whole token before deciding whether it is money. A suffix check
# inside a greedy digit regex used to allow the '7' in '78 percent'.
_NOT_MONEY = re.compile(
    r"\b(?:scholarship|scholarships|stipend|छात्रवृत्ति|expenses?|cost|fees?|marks?|scor(?:e|ed)|class|grade|age|years? old|semester|sem|roll|id|"
    r"phone|contact|mobile|number|account|certificate|aadha+r|date|exam|registration|students?|attendance|"
    r"loan|rent|price|pin|code|discount|rank|tax|application)\b|खर्च|अंक|कक्षा|क्लास|मार्क्स|सर्टिफ़?िकेट|उम्र|फ़?ीस|नंबर|फोन|प्रमाण|सेमेस्टर", re.I)
_NON_AMOUNT_SUFFIX = re.compile(
    r"\s*(?:%|percent|per cent|प्रतिशत|परसेंट|पर्सेंट|पर्सेन्ट|मार्क्स|pratishat|fees?\b|फीस|marks?\b|out of|/|[-:]\d|years? old|साल का|अंक|students?|people|months?\b|days?\b)", re.I)


def income_amount_mentions(text: str) -> list[NumericMention]:
    """Associate monetary tokens with income, including a coordinated second value."""
    source = _canonical_digits(text)
    anchors = list(_INCOME_ANCHOR.finditer(source))
    if not anchors or len(source) > 4000:
        return []
    if re.fullmatch(r"\s*(?:i have no income|my family has no income)[.!। ]*", source, re.I):
        m = re.search(r"no income", source, re.I)
        return [NumericMention(0,"rupees",*m.span(),m[0])]
    # A compact capital L after a number is ambiguous. Require an explicit
    # INR confirmation even with an income anchor. Never infer it for volumes.
    compact = re.fullmatch(
        r"(?i:(?:our |हमारे )?(?:annual family income|family annual income|परिवार की सालाना आय)(?: is)?)"
        r"\s+(\d{1,3}(?:\.\d{1,2})?)L(?: hai| है)?[.। ]*", source)
    if compact:
        return [NumericMention(int(Decimal(compact[1])*100000), "rupees", compact.start(1),
                               compact.end(1)+1, compact[1]+"L", "conflict")]
    tokens = money_tokens(text)
    change = has_correction_cue(text) or re.search(r"this year|इस साल|इस वर्ष", source, re.I)
    amounts = []
    for token in sorted(tokens, key=lambda n: n.start):
        prefix, suffix = source[:token.start], source[token.end:]
        if re.search(r"\bout of\s*$", prefix, re.I) or re.match(r"\s*cgpa\b", suffix, re.I):
            continue
        if token.unit == "percent" or _NON_AMOUNT_SUFFIX.match(suffix) or token.value >= 1_000_000_000:
            continue
        if token.unit == "number" and (0 < token.value < 100 or 1900 <= token.value <= 2100
                                      and not re.match(r"\s*(?:rupees?|रुपये|per month)", suffix, re.I)):
            continue
        prior = [a for a in anchors if a.end() <= token.start]
        following = [a for a in anchors if a.start() >= token.end]
        between = prefix[prior[-1].end():] if prior else None
        if between is None and re.search(r"fees?|scholarship|फीस|छात्रवृत्ति", prefix, re.I):
            continue
        if between is None and following and (change or token.unit == "rupees"):
            between = source[token.end:following[0].start()]
        if between is None or len(between) > 90 or _NOT_MONEY.search(between):
            continue
        if re.search(r"(?:\bunknown\b|\bnot sure\b|\b(?:usd|dollars?|eur|gbp|euros?)\b|[$£€])", between, re.I) and not amounts:
            continue
        # An unparsed preceding number may be part of a damaged compound.
        # Never accept the surviving suffix as the entire income.
        if not amounts and re.search(r"\d", between) and not change:
            continue
        if re.search(r"[!?।]|\.(?!\d)", between) and not change:
            continue
        if amounts and prior and prior[-1].end() <= amounts[-1].start:
            link = source[amounts[-1].end:token.start]
            if not change and not re.fullmatch(
                    r"\s*(?:rupees|रुपये|monthly|yearly|annual(?:ly)?|per (?:month|year)|मासिक|सालाना)?"
                    r"\s*(?:and|or|या|और|ya|aur|,)\s*", link, re.I):
                continue
        if re.search(r"(?:\bnot|\bno|नहीं|nahi)\s*$", between, re.I) and not change:
            continue
        amounts.append(token)
    return amounts


_CORRECTION_CUE = re.compile(
    r"\b(?:sorry|correction|corrected|instead|actually|i meant|nahi|nahin|nhi|rather|previously|earlier i said|the correct amount|actual income|change(?:d)?|galat)\b|"
    r"नहीं|गलत|सुधार|पहले.{0,55}(?:लेकिन|परंतु).{0,35}(?:सही|वास्तविक)|पहले.{0,35}बताया.{0,55}लेकिन",
    flags=re.IGNORECASE,
)


def replacement_index(text, first, second):
    """Resolve the contrast between two mentions, or withhold an unordered pair."""
    link = text[first.end:second.start]
    if re.search(r"\b(?:or|ya)\b|(?<!\S)या\s", link, re.I):
        return None
    if re.search(r"\b(?:instead of|rather than|not)\s*(?:₹\s*)?$", link, re.I) or re.match(
            r"\s*(?:nahin?\b|नहीं)", text[second.end:], re.I):
        return 0
    if re.search(r"(?:नहीं|nahin?\b|\bto\b|गलत|सुधार|बल्कि|लेकिन|अब|correct|actually|sorry|meant|now|rather|but|सही|पहले|galat)", link, re.I):
        return 1
    if (re.search(r"\bwas\s*(?:₹\s*)?$", text[:first.start], re.I)
            and re.search(r"\bis\b", link, re.I)) or re.match(r"\s*now\b", text[second.end:], re.I):
        return 1
    if re.search(r"\b(?:not|previously|earlier i said)\s*(?:₹\s*)?$|पहले.{0,24}$", text[:first.start], re.I):
        return 1
    return None


def contextual_income_change(text: str, known: int | float) -> NormalizedIncome | None:
    """A fieldless contrast is meaningful only if the old amount matches memory."""
    if re.fullmatch(r"(?:actually|correction|i meant|सुधार)[, :]+(?:it is |it's )?₹\s*[\d,]+(?:\.\d{1,2})?(?: hai| है)?[.। ]*", text, re.I):
        return normalize_income_details("income " + text[text.index("₹"):])
    if not has_correction_cue(text) or not re.fullmatch(
            r"(?:i meant|actually|correction)?[\s:,₹\d.]+(?:lakhs?\s*,?\s*)?(?:instead of|rather than|not)[\s₹\d,.]+(?:lakhs?)?", text.strip().rstrip("."), re.I):
        return None
    probe = "income " + text
    change = normalize_income_details(probe)
    if change and change.previous_value_text:
        old = normalize_indian_number(change.previous_value_text)
        if old and old.value == known:
            return change
    return None


def _candidate(text: str, *, mentions: list[NumericMention] | None = None) -> NormalizedIncome | None:
    """Normalize one contextual income amount, retaining corrections and ambiguity."""

    source = _canonical_digits(text)
    values = income_amount_mentions(text) if mentions is None else mentions
    correction = _CORRECTION_CUE.search(source)
    historical_change = bool(re.search(
        r"\b(?:last year|previous year|this year|in the current year)\b|पिछले साल|इस साल|पिछले वर्ष|इस वर्ष",
        source,
        flags=re.IGNORECASE,
    ))
    if len(values) == 2 and re.search(r"\b(?:or|ya)\b|(?<!\S)या\s", source[values[0].end:values[1].start], re.I):
        return None
    if len(values) == 2 and correction:
        index = replacement_index(source, *values)
        if index is None:
            return None
        previous, corrected = values[1-index], values[index]
        amount = corrected.value
        correction_detected = True
        previous_text = previous.original_text
        corrected_text = corrected.original_text
    elif len(values) == 2 and historical_change:
        previous, corrected = values
        amount = corrected.value
        correction_detected = False
        previous_text = previous.original_text
        corrected_text = corrected.original_text
    elif len(values) == 1:
        amount = values[0].value
        correction_detected = False
        previous_text = None
        corrected_text = None
    else:
        return None

    # Scope ownership and period to the amount's clause. An exam last year
    # or a separate statement about a family must not annualize personal income.
    chosen = corrected if len(values) == 2 else values[0]
    before, after = source[:chosen.start], source[chosen.end:]
    boundary = r"[!?;।]|\.(?!\d)|\b(?:and|but|aur|lekin)\b|और|लेकिन"
    local = (re.split(boundary, before, flags=re.I)[-1] + chosen.original_text
             + re.split(boundary, after, maxsplit=1, flags=re.I)[0])
    if _INCOME_ANCHOR.search(local):
        source = local
    if len(values) == 2 and correction_detected:
        replacement = (text[previous.end:] if chosen.start > previous.start else text[:previous.start])
        if _INCOME_ANCHOR.search(replacement) and corrected.start > previous.start:
            source = replacement
    if historical_change and len(values) == 2 and not correction_detected:
        source = text

    monthly = bool(re.search(
        r"monthly|per month|each month|a month|मासिक|मंथली|प्रतिमाह|हर महीने|महीने की|mahine ka|mahine ki|prati mahina",
        source,
        flags=re.IGNORECASE,
    ))
    annual = bool(re.search(
        r"annual|annually|yearly|per year|a year|last year|this year|previous year|सालाना|वार्षिक|साल की|हर साल|पिछले साल|इस साल|पिछले वर्ष|इस वर्ष|saalana|salana|prati varsh|per annum",
        source,
        flags=re.IGNORECASE,
    ))
    period = "monthly" if monthly and not annual else "annual" if annual and not monthly else None

    for label, pattern in (("daily",r"daily|per day|दैनिक|रोजाना|rozana"), ("weekly",r"weekly|per week|साप्ताहिक|har hafte")):
        if re.search(pattern,source,re.I):
            period = label if not period else None

    family = bool(re.search(
        r"\bour (?:(?:annual|monthly) )?income|family|household|फ़?ैमिली|परिवार|पारिवारिक|घर की|pari[vw]aar?|pari[vw]ar|ghar ki|hamaari? (?:saalana |salana )?(?:income|aay)|hamari (?:saalana |salana )?(?:income|aay)",
        source,
        flags=re.IGNORECASE,
    ))
    other = bool(re.search(
        r"(?:father|mother|spouse|partner)(?:'s|s)? (?:income|salary|earnings)|(?:father|mother|spouse|partner) earns?|"
        r"पिता की आय|पापा की आय|माता की आय|pitaji ki aay|papa ki income|maa ki income",
        source,
        flags=re.IGNORECASE,
    ))
    personal = bool(re.search(
        r"\bmy\s+(?:(?:personal|annual|monthly|yearly)\s+)?(?:income|salary|earnings)\b|\bi\s+(?:earn|make|receive|get)\b|personal income|मेरी (?:(?:वार्षिक|मासिक|सालाना) )?(?:आय|कमाई|सैलरी|salary|आमदनी)|meri (?:(?:annual|monthly|yearly) )?(?:aay|salary|income)",
        source,
        flags=re.IGNORECASE,
    ))
    owner = "personal" if personal and not family and not other else "family" if family and not other else "other" if other and not family else None

    if not family:
        if re.search(r"\b(?:guardian|abhibhavak)\b|अभिभावक",source,re.I):
            owner = "guardian"
        elif re.search(r"\b(?:parents?|father|mother|papa|pitaji)\b|पिता|माता",source,re.I):
            owner = "parent"
        elif re.search(r"\bi have no income\b|(?:my|meri|मेरी)\s+(?:daily|weekly|दैनिक|साप्ताहिक)\s+(?:income|आय)",source,re.I):
            owner = "personal"

    approximate = True if re.search(
        r"\babout\b|\bapprox(?:imately)?\b|\baround\b|\broughly\b|लगभग|करीब|करीबन|lagbhag|karib|takriban",
        source,
        flags=re.IGNORECASE,
    ) else None
    return NormalizedIncome(
        amount=amount, currency=chosen.currency, expression=chosen.original_text,
        period=period,
        owner=owner,
        approximate=approximate,
        correction_detected=correction_detected,
        previous_value_text=previous_text,
        corrected_value_text=corrected_text,
    )


def interpret_income(text, *, mentions=None):
    values = income_amount_mentions(text) if mentions is None else mentions
    candidate = _candidate(text, mentions=values)
    if candidate:
        status = {"INR":"valid", "conflict":"ambiguous"}.get(candidate.currency,"unsupported")
        return IncomeDecision(status, candidate)
    if values:
        return IncomeDecision("ambiguous")
    if _INCOME_ANCHOR.search(text) or re.search(r"\bsaa?lana\b.*(?:lakh|rup|aaee)",text,re.I):
        return IncomeDecision("invalid" if re.search(r"\d", text) else "unknown")
    return IncomeDecision("absent")


def normalize_income_details(text, *, mentions=None):
    decision = interpret_income(text, mentions=mentions)
    return decision.candidate if decision.status == "valid" else None


def has_correction_cue(text: str) -> bool:
    """Return whether wording explicitly signals a correction, not just a past change."""

    return bool(_CORRECTION_CUE.search(_canonical_digits(text)))
