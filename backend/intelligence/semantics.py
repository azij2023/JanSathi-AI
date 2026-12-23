"""Local semantic cues. Only bounded academic values can become session facts."""
from dataclasses import dataclass, replace
import re

from .normalization import NumericMention, find_numeric_mentions, has_correction_cue, replacement_index

# Split only where a completed predicate is followed by a fresh subject.
# Matching on the original string keeps numeric offsets valid for evidence.
BOUNDARY = re.compile(
    r"[,;!?।]|\.(?!\d)|\b(?:and|but|whereas|while|however|aur|lekin|balki|actually)\b|और|लेकिन|मगर|बल्कि"
    r"|(?:(?<=\bhai)|(?<=\bhain)|(?<=है)|(?<=हैं)|(?<=था)|(?<=थी)|(?<=\btha)|(?<=\bthi))"
    r"\s+(?=mer[aei]\b|us(?:ne|ki|ka|ko)\b|mujhe\b|मेर[ाेी]|उस(?:ने|की|का|को)|मुझे|class\s+\d)"
    r"|\s+(?=(?:he|she|they)\s+(?:got|scored|studies|is)\b|(?:our|my)\s+(?:annual|family|income)\b|i need\b)",
    re.I)
RESULTS = {"previous", "achieved", "reported"}
SPEAKER_RESULT = re.compile(
    r"\b(?:i (?:got|scored|achieved|passed)|my (?:own )?(?:marks\b|result|score)|mere (?:marks\b|\d+\s*(?:%|percent)))"
    r"|मेरे (?:अंक|\d+\s*(?:%|प्रतिशत))|मैंने.{0,20}अंक|मुझे.{0,18}अंक मिले", re.I)


def clause(text, start, end):
    left = BOUNDARY.split(text[max(0, start-80):start])[-1]
    right = BOUNDARY.split(text[end:end+80], 1)[0]
    return left, right


@dataclass(frozen=True)
class Percentage:
    mention: NumericMention
    kind: str
    expression: str


# Non-result cues take precedence over words like "got" and "marks".
_CUES = (
    ("attendance", r"attendance|उपस्थिति|हाज़?िरी|हाजिरी|ha[az]iri|hazri"),
    ("fee_concession", r"fees?.{0,15}(?:waiv|concession|discount|off|maaf)|फीस.{0,15}(?:छूट|माफ)"),
    ("threshold", r"minimum|threshold|cut[- ]?off|at least|requirement|eligib|needed|required|न्यूनतम|कम से कम|पात्रता|zaroori"),
    ("scholarship", r"scholarship|छात्रवृत्ति|chhatravritti"),
    ("other", r"discount|interest|tax|battery|price|increase|profit|humidity|practice|mock exam|mock test|छूट|ब्याज|कीमत|बैटरी|मुनाफा"),
    ("predicted", r"predict|forecast|projected|अनुमान|anumaan"),
    ("expected", r"expect|likely|anticipat|उम्मीद|संभावना|u[m]+[ei]+d"),
    ("target", r"\b(?:want|aim|aiming|goal|target|hope|hoping|planning|trying|wish|will|next year|intend|lana|laana|chahiye)\b"
               r"|लक्ष्य|लाना|चाहत|लाने|अगले साल"),
    ("ambiguous", r"didn['’]t|did not|not sure|maybe|if i|could i|can i|क्या|पता नहीं|शायद|pata nahi|shayad|नहीं (?:आए|मिले)|nahi (?:aaye|mile)"),
    ("previous", r"previous|last (?:exam|test|year|term)|पिछल|pich+h?l"),
    ("achieved", r"\b(?:scored|got|received|obtained|achieved|secured|aaye|aye|milaa?|mile|kiy[ae]|passed|completed)\b"
                 r"|मिले|मिला|प्राप्त|आए|आये|हासिल|पास की"),
    ("reported", r"\b(?:marks?|score|result|percentage|ank)\b|अंक|मार्क्स|नंबर|परिणाम"),
)
_PATTERNS = [(kind, re.compile(pattern, re.I)) for kind, pattern in _CUES]


def percentages(text: str) -> tuple[Percentage, ...]:
    items = [n for n in find_numeric_mentions(text) if n.unit == "percent"]
    results = []
    for i, item in enumerate(items):
        left, right = clause(text, item.start, item.end)
        if i:
            left = left[len(left) - min(len(left), item.start - items[i-1].end):]
        if i+1 < len(items):
            right = right[:items[i+1].start - item.end]
        phrase = (left + item.original_text + right).strip()
        # Exclude the unit itself ("percentage") from the semantic cues.
        context = left + " " + right
        kind = next((k for k, pattern in _PATTERNS if pattern.search(context)), "ambiguous")
        if kind == "scholarship" and re.search(r"marks|scored|अंक", context, re.I):
            kind = next((k for k, pattern in _PATTERNS if k != "scholarship" and pattern.search(context)), kind)
        if "out of" in item.original_text.lower() and kind in RESULTS | {"ambiguous"}:
            if re.fullmatch(r"\s*\d+\s+out of\s+\d+[.!। ]*", text, re.I):
                kind = "ambiguous"
            elif not re.search(r"\b(?:marks?|scores?|scored|result|exam|ank|class|grade)\b|अंक|परीक्षा", phrase, re.I):
                kind = "other"
            elif kind == "ambiguous" and re.search(r"\bmarks?\b", item.original_text, re.I):
                kind = "reported"
        if not 0 <= item.value <= 100:
            kind = "invalid"
        results.append(Percentage(item, kind, phrase))
    if len(results) == 2 and results[0].kind in RESULTS and results[1].kind == "ambiguous":
        link = text[items[0].end:items[1].start]
        if re.fullmatch(r"\s*(?:or|and|या|और|ya|aur|,)\s*", link, re.I):
            results[1] = replace(results[1], kind=results[0].kind)
    if (len(results) == 2 and has_correction_cue(text)
            and not re.search(r"\b(?:or|ya)\b|(?<!\S)या\s", text[items[0].end:items[1].start], re.I)
            and all(p.kind in RESULTS | {"ambiguous"} for p in results)):
        first, second = items
        replacement = replacement_index(text, first, second)
        if replacement is None:
            return tuple(results)
        old = 1 - replacement
        results[old] = replace(results[old], kind="superseded")
        results[1-old] = replace(results[1-old], kind="achieved")
    return tuple(results)


RELATIONS = {
    "son": r"\b(?:my|our) son\b|(?:मेर[ाे]|अपने) (?:बेट[ाे]|पुत्र)|\bmer[ae] (?:bet[ae]|putra)\b",
    "daughter": r"\b(?:my|our) daughter\b|(?:मेरी|अपनी) (?:बेटी|पुत्री)|\bmeri (?:beti|putri)\b",
    "child": r"\b(?:my|our) (?:child|children)\b|मेर[ाे] (?:बच्च[ाे]|संतान)|\bmer[ae] (?:bach+ch?[ae]|bach+[ae]|santaan)\b",
    "dependent": r"\bmy depend[ae]nt\b|मेर[ाीे] आश्रित|\bmer[ai] dependent\b",
    "brother": r"\bmy brother\b|मेर[ाे] भाई|\bmer[ae] bhai\b",
    "sister": r"\bmy sister\b|मेरी बहन|\bmeri (?:behen|bahan|behan)\b",
}
SELF = re.compile(r"\b(?:for myself|for me\b|i (?:am|study|attend)|i['’]m|main\b|mai\b)|मैं(?:\s|$)|अपने लिए", re.I)


def beneficiaries(text, studying):
    matches = []
    explicit = {value: re.search(pattern, text, re.I) for value, pattern in RELATIONS.items()}
    for value, match in explicit.items():
        if not match and any(explicit.values()):
            match = re.search(r"(?:\band\b|\baur\b|और)\s+(?:" + {
                "son": "son|beta|बेटा", "daughter": "daughter|beti|बेटी",
                "brother": "brother|bhai|भाई", "sister": "sister|behen|बहन",
            }.get(value, "(?!)") + ")", text, re.I)
        if match:
            matches.append((value, match[0]))
    speaker = SELF.search(text)
    if speaker and (studying or re.search(r"for myself|for me\b|अपने लिए", text, re.I)):
        matches.append(("self", speaker[0]))
    if matches and matches[0][0] != "self" and (match := SPEAKER_RESULT.search(text)):
        matches.append(("self", match[0]))
    return matches


_STAGES = {
    "postgraduate": r"post[ -]?graduate|\bpg\b|स्नातकोत्तर",
    "undergraduate": r"under[ -]?graduate|\bug\b|स्नातक(?!ोत्तर)",
    "college": r"\bcollege\b|कॉलेज|महाविद्यालय",
    "university": r"\buniversity\b|विश्वविद्यालय",
}
_COURSES = {
    "BSc": "बीएससी|बी एस सी", "MSc": "एमएससी|एम एस सी",
    "BTech": "बीटेक|बी टेक", "MTech": "एमटेक|एम टेक",
    "BA": "बीए|बी ए", "MA": "एमए|एम ए", "BCom": "बीकॉम|बी कॉम", "MCom": "एमकॉम|एम कॉम",
    "Diploma": "डिप्लोमा", "Bachelor": "बैचलर", "Master": "मास्टर",
}
_ORDINALS = (
    r"first|1st|पहला|पहली|पहले|प्रथम|pehl[aei]|pahl[aei]",
    r"second|2nd|दूसरा|दूसरे|दूसरी|द्वितीय|dusr[aei]|doosr[aei]",
    r"third|3rd|तीसरा|तीसरे|तीसरी|तृतीय|teesr[aei]|tisr[aei]",
    r"final|अंतिम|आखिरी|फाइनल|aakhri",
)
SEMESTER = r"(?:sem(?:ester)?|सेमेस्टर)"
YEAR = r"(?:year|yr|saal|sal|साल|वर्ष)"


def higher_education(text):
    """Yield only explicitly named current attributes. Never derive a degree from a stage."""
    for part in re.split(r"[!?;।]|\.(?:\s+|$)|\b(?:but|now|currently)\b|लेकिन|अभी", text, flags=re.I):
        if re.search(r"completed|graduated|passed|planning to join|want to (?:join|study)|will join|पूरा किया|कर चुका", part, re.I):
            continue
        for stage, pattern in _STAGES.items():
            match = re.search(pattern, part, re.I)
            if match and not re.search(r"(?:college|university|कॉलेज|विश्वविद्यालय) (?:fees?|फीस)", part, re.I):
                yield "education_stage", stage, match[0]
                break
        for name, variants in _COURSES.items():
            english = (name[0] + r"[. -]?" + name[1:] if name[1].isupper()
                       else name + (r"(?:['’]?s)?(?: degree)?" if name != "Diploma" else ""))
            if match := re.search(rf"\b{english}\b|(?:{variants})(?![\u0900-\u0963])", part, re.I):
                yield "course", name, match[0]
        for index, ordinal in enumerate(_ORDINALS):
            prefix = rf"(?<!\w)(?:{ordinal})[- ]*"
            if match := re.search(prefix + YEAR, part, re.I):
                yield "academic_year", ("first", "second", "third", "final")[index], match[0]
            if index < 3 and (match := re.search(prefix + SEMESTER, part, re.I)):
                yield "semester", index+1, match[0]
        if match := re.search(rf"{SEMESTER}\s*[-:]?\s*(\d{{1,2}})\b|(?<!\w)(\d{{1,2}})(?:st|nd|rd|th|वीं|वां)?\s*{SEMESTER}", part, re.I):
            number = int(match[1] or match[2])
            if number:
                yield "semester", number, match[0]
        if match := re.search(r"\b(?:not enrolled|enrolled|registered as a student)\b|नामांकित(?: नहीं)?", part, re.I):
            yield "student_status", "not_enrolled" if re.search("not|नहीं", match[0], re.I) else "enrolled", match[0]
        elif match := re.search(r"\b(?:a |college |university |school )student\b|छात्रा?(?!वृत्ति)|विद्यार्थी", part, re.I):
            yield "student_status", "student", match[0]
