"""Whole-token phrase replacement, including combining marks in Hindi."""
import re
import unicodedata

from backend.intelligence.normalization import find_numeric_mentions

ALIASES = {
    "income certificate": ("income ka certificate", "kamai ka proof", "aay praman patra", "आय प्रमाणपत्र"),
    "documents": ("papers", "document", "दस्तावेज़", "दस्तावेज", "कागज़", "कागज", "kagaz", "kaagaz"),
    "marksheet": ("mark sheet", "ankpatra"),
    "income": ("आय", "कमाई", "kamai", "aay", "aamdani"),
    "marks": ("अंक", "नंबर", "ank", "percentage", "percent", "प्रतिशत"),
    "minimum": ("न्यूनतम", "kam se kam", "minimum required"),
    "limit": ("सीमा", "seema", "maximum", "अधिकतम"),
    "guardian": ("अभिभावक", "parent"), "minor": ("नाबालिग", "nabalig"),
    "alternative": ("instead of", "बदले", "विकल्प", "badle", "replacement"),
    "review": ("समीक्षा", "जांच", "jaanch"), "ambiguous": ("unclear", "अस्पष्ट", "confusing"),
    "missing": ("गायब", "missing information"), "referral": ("रेफरल",),
    "education level": ("class", "कक्षा", "kaksha"), "student status": ("छात्र स्थिति",),
    "bank proof": ("bank ka proof", "bank account proof"), "mock application": ("नमूना आवेदन",),
}


def clean(text: str) -> str:
    text = unicodedata.normalize("NFC", text.casefold())
    return " ".join(re.findall(r"\d+(?:\.\d+)?|[a-z\u0900-\u0963\u0970-\u097f]+|%", text))


def alias_map(documents=(), aliases=ALIASES):
    mapping = {clean(s): key for key, values in aliases.items() for s in values}
    for doc in documents:
        names = doc["aliases"]
        if names.get("en"):
            for values in names.values():
                for s in values:
                    mapping[clean(s)] = clean(names["en"][0])
    return mapping


def normalize(text: str, aliases=None) -> str:
    text = re.sub(r"n['’]t\b", " not", text, flags=re.I)
    text = text.translate(str.maketrans("०१२३४५६७८९", "0123456789"))
    for m in reversed(find_numeric_mentions(text)):
        unit = " %" if m.unit == "percent" else ""
        text = text[:m.start] + str(m.value) + unit + text[m.end:]
    words = clean(text).split()
    mapping = alias_map() if aliases is None else aliases
    width = max((len(k.split()) for k in mapping), default=1)
    result = []
    i = 0
    while i < len(words):
        for end in range(min(len(words), i + width), i, -1):
            phrase = " ".join(words[i:end])
            if phrase in mapping or end == i + 1:
                result.append(mapping.get(phrase, phrase))
                i = end
                break
    return " ".join(result)


STOP = set("what how is are which the a b for in of my do i need to can me on and or please this that about "
           "का की के क्या है हैं लिए में मुझे कौन से पर और ko ka ki ke kya hai hain chahiye mera mere "
           "pathway demo fictional invented example only development testing software".split())


def terms(normalized: str) -> set[str]:
    return set(normalized.split()) - STOP
