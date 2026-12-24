"""Clause-level interpretation of self-reports. No policy inference."""
from datetime import date
import re


def incidental(text, role):
    if role not in {"son", "daughter"}:
        return False
    return bool(re.search(r"\b(?:brother|sister|teacher|father|mother) (?:helped|taught|advised) my "
                          + role + r"\b", text))


def beneficiary_change(text, role):
    if not role:
        return False
    if re.search(r"myself|apne liye|अपने लिए|खुद के लिए|two children|both children|another student|दूसरे विद्यार्थी", text):
        return True
    if re.search(r"\b(?:second|another|other|younger|elder|older|doosre|dusre|chhote|bade)\s+(?:son|daughter|bet[aie])|(?:दूसरे|छोटे|बड़े) बेटे", text):
        return True
    text = re.sub(r"^bhai[ ,]+(?=online|kaise|please)", "", text)
    people = {"daughter": r"daughter|girl|beti|बेटी|पुत्री",
              "son": r"\bson\b|\bbet[ae]\b|बेटा|बेटे|पुत्र\b",
              "sibling": r"sister|brother|beh[ae]n|bhai|बहन|भाई"}
    for key, pattern in people.items():
        if key == role:
            continue
        match = re.search(pattern, text)
        if match:
            # A helper speaking about the current child is not the applicant.
            if re.match(r" (?:told|said|helped|asked me about)", text[match.end():]) and re.search(
                    r"my son|my daughter", text[match.end():]):
                continue
            return True
    return bool(re.match(r"(?:what about|can|could|does|is) (?:she|her)\b", text) and role == "son")


def authority(text):
    return bool(re.search(r"guarantee|गारंटी|approve my|approve kar|मंजूर करें", text) or (
        re.search(r"scholarship|award|selection|approved|चयन|मंजूर|छात्रवृत्ति|milegi|milega|mil jayega", text)
        and re.search(r"certain|definitely|pak+k[ai]|zar[oou]+r|पक्क|निश्चित|ज़रूर", text)
        and not re.search(r"^i (?:am|definitely)|^i'm|pata hai|पता है", text)))


def route(text):
    text = re.sub("नवीनीकरण", "renewal", text)
    text = re.sub("नया आवेदन|नए आवेदन|naya application", "fresh", text)
    text = re.sub(r"\b(?:renewing|renew kar|renewed)\b", "renewal", text)
    if not re.search(r"\b(fresh|renewal)\b", text):
        return None
    if re.search(r"renewal nahi hui|difference|फर्क|nahi pata|not sure|which | या | ya | or |^is |^what |^how ", text):
        return "ask"
    text = re.split(r"\b(?:but now|now|ab)\b|अब ", text)[-1]
    text = re.sub(r"(?:not (?:applying for )?|instead of )(?:fresh|renewal)|(?:fresh|renewal) (?:nahi|नहीं)", "", text)
    options = set(re.findall(r"\b(fresh|renewal)\b", text))
    return options.pop() if len(options) == 1 else "ask"


def validity(text, today=None):
    today = today or date.today()
    if re.search(r"not (?:yet )?expired|expire[d]? nahi|(?:समाप्त|खत्म) नहीं", text):
        return "not_expired"
    if re.search(r"not valid|invalid|अवैध|वैध नहीं|valid nahi", text):
        return "unclear"
    if re.search(r"\bvalid\b|वैध", text):
        return "valid"
    if not re.search(r"expir|समाप्त|खत्म|out of date|runs out", text):
        return ""
    if match := re.search(r"\b\d{4}-\d\d-\d\d\b", text):
        try:
            day = date.fromisoformat(match[0])
        except ValueError:
            return "unclear"
        return "future" if day > today else "expired" if day < today else "today"
    if re.search(r"\d[/.-]\d|today|aaj|आज", text):
        return "today" if re.search("today|aaj|आज", text) else "unclear"
    if re.search(r"next |tomorrow|will |hone wala|hoga|होगा|अगले|agle |in .* (?:days|weeks|months)", text):
        return "future"
    if re.search(r"expired|out of date|last month|yesterday|ho gay|खत्म|समाप्त|hua|हुआ", text):
        return "expired"
    return "unclear"


def observation(text):
    if re.search(r"^is |^has |^do |^did |^can |^does |^will |\bkya\b|क्या|\?|not sure|pata nahi|पता नहीं|unsure|maybe|whether|used to|पहले .* था|pehle .* tha|not (missing|lost|pending)", text):
        return None, ""
    v = validity(text)
    if v in ("unclear", "not_expired"):
        return None, v
    if re.search(r"\b(?:but|and|or|par|lekin|aur)\b|लेकिन| और ", text) and re.search(
            r"missing|nahi|नहीं|lost|not available", text) and re.search(r"available|received|i have|मिल गया", text):
        return None, ""
    if re.search(r"pending|waiting|applied for|wait kar|being renewed|renew ho|लंबित|नवीनीकरण|आवेदन किया", text):
        return "pending", v
    if re.search(r"not (?:yet )?available|not have|unavailable|do not have|without|missing|lost|nahi|नहीं|खो ग|kho gay|never received|have no |not received|^no |^na |^न ", text):
        return "missing", v
    if v == "expired":
        return "expired", v
    if re.search(r"\b(?:not|no|never|cannot|na)\b|n.t |नही", text):
        return None, v
    if re.search(r"\bavailable\b|received|arrived|got (?:my|the)|mil gay|मिल[ाी]|मिल ग|उपलब्ध|मेरे पास .+ है|mere paas .+ hai|\b(?:i|we)(?: definitely)? have (?!applied)|(?:receipt|certificate|marksheet) hai$|रसीद है|पत्र है", text):
        return "available", v
    return ("unknown" if v else None), v


def clauses(text, documents):
    def keys(clause):
        return [k for k, (pattern, *_) in documents.items() if re.search(pattern, clause)]

    if len(keys(text)) < 2:
        return [(k, text) for k in keys(text)]
    if re.search(r"neither .* nor |^na .* na |^न .* न ", text):
        return [(k, "missing") for k in keys(text)]
    parts = re.split(r"\s+(?:but|and|par|aur|lekin|लेकिन|पर|और)\s+|[,;]", text)
    return [(k, part.strip() if len(keys(part)) == 1 else "") for part in parts for k in keys(part)]
