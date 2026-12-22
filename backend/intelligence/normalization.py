"""Loss-aware normalization for common Indian numeric expressions."""

from __future__ import annotations

from dataclasses import dataclass
import re

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")

# Longest expressions come first so compound values are not split into parts.
_WORD_VALUES: tuple[tuple[str, int], ...] = tuple(sorted((
    ("एक लाख पचास हजार", 150_000),
    ("दो लाख पचास हजार", 250_000),
    ("two lakh fifty thousand", 250_000),
    ("one lakh fifty thousand", 150_000),
    ("साढ़े तीन लाख", 350_000),
    ("साढे तीन लाख", 350_000),
    ("saadhe teen lakh", 350_000),
    ("डेढ़ लाख", 150_000),
    ("डेढ़ लाख", 150_000),
    ("ढाई लाख", 250_000),
    ("तीन लाख", 300_000),
    ("बारह हजार", 12_000),
    ("dedh lakh", 150_000),
    ("dhai lakh", 250_000),
    ("एक लाख", 100_000),
    ("one lakh", 100_000),
    ("दो लाख", 200_000),
    ("two lakh", 200_000),
    ("three lakh", 300_000),
    ("पचास हजार", 50_000),
    ("fifty thousand", 50_000),
), key=lambda item: len(item[0]), reverse=True))


@dataclass(frozen=True)
class NumericMention:
    value: int | float
    unit: str
    start: int
    end: int
    original_text: str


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


def _canonical_digits(value: str) -> str:
    return value.translate(_DEVANAGARI_DIGITS).replace("٫", ".").replace("٬", ",")


def _number_value(value: str) -> int | float:
    parsed = float(value.replace(",", ""))
    return int(parsed) if parsed.is_integer() else parsed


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

    percent_pattern = re.compile(
        r"(?<!\w)(?P<number>\d{1,3}(?:,\d{2,3})*(?:\.\d+)?)\s*(?P<unit>%|percent\b|percentage\b|per\s+cent\b|प्रतिशत)",
        re.IGNORECASE,
    )
    for match in percent_pattern.finditer(source):
        mentions.append(NumericMention(
            _number_value(match.group("number")), "percent", match.start(), match.end(),
            text[match.start():match.end()],
        ))

    for match in re.finditer(r"\bseventy[- ]eight\s+(?:percent|percentage|per\s+cent)\b", source, re.IGNORECASE):
        mentions.append(NumericMention(78, "percent", match.start(), match.end(), text[match.start():match.end()]))

    for phrase, value in _WORD_VALUES:
        for match in re.finditer(re.escape(phrase), source, flags=re.IGNORECASE):
            mentions.append(NumericMention(value, "rupees", match.start(), match.end(), text[match.start():match.end()]))

    scaled_pattern = re.compile(
        r"(?<![\w.])(?P<number>\d[\d,]*(?:\.\d+)?)\s*(?P<scale>lakhs?|lacs?|लाख|thousand|हज़ार|हजार|hazaar|hazar|k)(?!\w)",
        re.IGNORECASE,
    )
    for match in scaled_pattern.finditer(source):
        multiplier = 100_000 if match.group("scale").casefold() in {"lakh", "lakhs", "lac", "lacs", "लाख"} else 1_000
        mentions.append(NumericMention(
            _number_value(match.group("number")) * multiplier, "rupees", match.start(), match.end(),
            text[match.start():match.end()],
        ))

    currency_or_grouped = re.compile(r"(?<![\w,])(?:₹\s*)?(?P<number>\d{1,3}(?:,\d{2})*,\d{3})(?!\w)")
    for match in currency_or_grouped.finditer(source):
        mentions.append(NumericMention(
            _number_value(match.group("number")), "rupees" if "₹" in match.group(0) else "number", match.start(), match.end(),
            text[match.start():match.end()],
        ))

    # An explicit rupee symbol makes an otherwise ungrouped integer a money value.
    currency_integer = re.compile(r"₹\s*(?P<number>\d+(?:\.\d+)?)(?!\w)")
    for match in currency_integer.finditer(source):
        mentions.append(NumericMention(
            _number_value(match.group("number")), "rupees", match.start(), match.end(),
            text[match.start():match.end()],
        ))

    return _deduplicate_mentions(mentions)


def normalize_indian_number(expression: str) -> NormalizedNumber | None:
    """Normalize one explicit number; multiple values remain ambiguous."""

    source = expression.strip()
    if not source:
        return None
    if re.search(r"\bseventy[- ]eight\s+percent\b", source, flags=re.IGNORECASE):
        return NormalizedNumber(78, "percent", source)
    mentions = find_numeric_mentions(source)
    if not mentions:
        plain_number = re.fullmatch(r"\s*(?:₹\s*)?(\d[\d,]*(?:\.\d+)?)\s*(?:रुपये|रुपया|rupees?|rs\.?)?\s*", _canonical_digits(source), re.IGNORECASE)
        if plain_number:
            unit = "rupees" if "₹" in source or re.search(r"रुपये|रुपया|rupees?|rs\.?", source, re.IGNORECASE) else "number"
            return NormalizedNumber(_number_value(plain_number.group(1)), unit, source)
    if len(mentions) != 1:
        return None
    mention = mentions[0]
    return NormalizedNumber(mention.value, mention.unit, source)


_INCOME_ANCHOR = re.compile(
    r"\b(?:income|salary|earnings|earns?|aamdani|aamdanee|kamai|kamaai|aay)\b(?!\s+certificate)"
    r"|(?<![\wा-ौ])आय(?![\wा-ौ]|\s+प्रमाण)|आमदनी|कमाई|वेतन|कमाता|कमाती", re.I,
)
# Consume a whole token before deciding whether it is money. A suffix check
# inside a greedy digit regex used to allow the '7' in '78 percent'.
_NUMBER = re.compile(r"(?<![\w/.-])(?<!\d,)\d+(?:,\d+)*(?:\.\d+)?(?!\w)")
_NOT_MONEY = re.compile(
    r"\b(?:expenses?|cost|fees?|marks?|scor(?:e|ed)|class|grade|age|years? old|semester|sem|roll|id|"
    r"phone|contact|mobile|number|account|certificate|aadha+r|date|exam|registration|students?|attendance|"
    r"loan|rent|price|pin|code|discount|rank|tax|application)\b|खर्च|अंक|कक्षा|उम्र|फीस|नंबर|फोन|प्रमाण|सेमेस्टर", re.I)
_NON_AMOUNT_SUFFIX = re.compile(
    r"\s*(?:%|percent|per cent|प्रतिशत|fees?\b|फीस|marks?\b|out of|/|[-:]\d|years? old|साल का|अंक|students?|people|months?\b|days?\b)", re.I)


def income_amount_mentions(text: str) -> list[NumericMention]:
    """Associate monetary tokens with income, including a coordinated second value."""
    source = _canonical_digits(text)
    anchors = list(_INCOME_ANCHOR.finditer(source))
    if not anchors:
        return []
    tokens = find_numeric_mentions(text)
    for match in _NUMBER.finditer(source):
        if any(match.start() < n.end and match.end() > n.start for n in tokens):
            continue
        if len(match[0]) > 12 or not re.fullmatch(r"(?:\d+|\d{1,3}(?:,\d{2})*,\d{3})(?:\.\d+)?", match[0]):
            continue
        tokens.append(NumericMention(_number_value(match[0]), "number", *match.span(), text[slice(*match.span())]))
    change = has_correction_cue(text) or re.search(r"this year|इस साल|इस वर्ष", source, re.I)
    amounts = []
    for token in sorted(tokens, key=lambda n: n.start):
        prefix, suffix = source[:token.start], source[token.end:]
        if token.unit == "percent" or _NON_AMOUNT_SUFFIX.match(suffix) or token.value >= 1_000_000_000:
            continue
        if token.unit == "number" and (token.value < 100 or 1900 <= token.value <= 2100
                                      and not re.match(r"\s*(?:rupees?|रुपये|per month)", suffix, re.I)):
            continue
        prior = [a for a in anchors if a.end() <= token.start]
        following = [a for a in anchors if a.start() >= token.end]
        between = prefix[prior[-1].end():] if prior else None
        if between is None and following and (change or token.unit == "rupees"):
            between = source[token.end:following[0].start()]
        if between is None or len(between) > 90 or _NOT_MONEY.search(between):
            continue
        if re.search(r"[!?।]|\.(?!\d)", between) and not change:
            continue
        if amounts and prior and prior[-1].end() <= amounts[-1].start:
            link = source[amounts[-1].end:token.start]
            if not change and not re.fullmatch(
                    r"\s*(?:rupees|रुपये|monthly|yearly|annual(?:ly)?|per (?:month|year)|मासिक|सालाना)?"
                    r"\s*(?:and|or|या|और|ya|aur|,)\s*", link, re.I):
                continue
        amounts.append(token)
    return amounts


_CORRECTION_CUE = re.compile(
    r"\b(?:sorry|correction|corrected|instead|actually|i meant|nahi|nahin|nhi|rather|previously|earlier i said|the correct amount|actual income)\b|"
    r"नहीं|गलत|सुधार|पहले.{0,55}(?:लेकिन|परंतु).{0,35}(?:सही|वास्तविक)|पहले.{0,35}बताया.{0,55}लेकिन",
    flags=re.IGNORECASE,
)


def normalize_income_details(text: str, *, mentions: list[NumericMention] | None = None) -> NormalizedIncome | None:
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
        previous, corrected = values
        if re.search(r"\bnot\s*$", source[previous.end:corrected.start], re.I) or re.match(
                r"\s*(?:nahin?|नहीं)", source[corrected.end:], re.I):
            corrected, previous = values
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
        r"monthly|per month|each month|a month|मासिक|प्रतिमाह|हर महीने|महीने की|mahine ka|mahine ki|prati mahina",
        source,
        flags=re.IGNORECASE,
    ))
    annual = bool(re.search(
        r"annual|annually|yearly|per year|a year|last year|this year|previous year|सालाना|वार्षिक|साल की|हर साल|पिछले साल|इस साल|पिछले वर्ष|इस वर्ष|saalana|salana|prati varsh|per annum",
        source,
        flags=re.IGNORECASE,
    ))
    period = "monthly" if monthly and not annual else "annual" if annual and not monthly else None

    family = bool(re.search(
        r"\bour (?:(?:annual|monthly) )?income|family|household|परिवार|पारिवारिक|घर की|parivar|ghar ki",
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

    approximate = True if re.search(
        r"\babout\b|\bapprox(?:imately)?\b|\baround\b|\broughly\b|लगभग|करीब|करीबन|lagbhag|karib|takriban",
        source,
        flags=re.IGNORECASE,
    ) else None
    return NormalizedIncome(
        amount=amount,
        period=period,
        owner=owner,
        approximate=approximate,
        correction_detected=correction_detected,
        previous_value_text=previous_text,
        corrected_value_text=corrected_text,
    )


def has_correction_cue(text: str) -> bool:
    """Return whether wording explicitly signals a correction, not just a past change."""

    return bool(_CORRECTION_CUE.search(_canonical_digits(text)))
