"""Clause-level interpretation of self-reports. No policy inference."""
from datetime import date, datetime, timedelta, timezone
import re


CYCLE = re.compile(r"(?<![\d/-])(20\d{2})\s*[-/‐‑‒–—−]\s*(20\d{2}|\d{2})(?!\d|\s*[-/]\d)")


def academic_years(text):
    years = set()
    for match in CYCLE.finditer(text):
        start, finish = match.groups()
        following = str(int(start) + 1)
        years.add(start + "-" + following[-2:] if following.endswith(finish) else "ambiguous")
    return years


def applicant_clause(text, role):
    """Exclude examples, denied recipients and helpers, preserving later independent requests."""
    text = re.sub(r'"[^"]*"|“[^”]*”', "", text)
    text = re.sub(r"\bnot (?:for )?my [\w-]+\b", "", text)
    if role in ("son", "daughter"):
        text = re.sub(r"\bmy [\w-]+ (?:is )?(?:helping|helped|assisting|advising|advised|taught) my "
                      + role + r"\b", "my " + role, text)
        text = re.sub(r"(?:मेरे बेटे|मेरी बेटी|mere bete|meri beti).*?(?:मदद कर रही|help kar rahi)", "", text)
    return text


def additional_applicant(text, role):
    person = re.search(r"\b(?:my|our) ([\w-]+) (?:also )?(?:apply|qualify|register|enrol|be eligible)\b", text)
    if person and person[1] not in (role, "child", "student", "kid"):
        return True
    if re.search(r"(?:मेरी|मेरे|मेरा)\s+\S+(?: भी)?\s+.*(?:पात्र|आवेदन)|"
                 r"\bmer[iae] [\w-]+ (?:bhi )?(?:eligible|apply|qualify)", text):
        if not re.search(r"बेट[ाे]|bet[ae]" if role == "son" else r"बेटी|beti", text):
            return True
    if re.search(r"\b(?:my|our) [\w-]+'s (?:child|son|daughter|ward)|"
                 r"(?:mere|meri|मेरे|मेरी) (?:\S+ ){1,3}(?:ke|ki|के|की) (?:bet|bach|बेट|बच्च)", text):
        return True
    return bool(re.search(
        r"\b(?:two|three|four|five|both|several|pair of|multiple|[2-9]|do|teen|chaar|dono|kai|paanch) "
        r"(?:pupils|learners|kids|students|classmates|applicants|girls|boys|sons|daughters|beton|ladkon|ladkiyon|cousins|children)\b|"
        r"(?:दो|तीन|चार|कई|पाँच|दोनों) (?:विद्यार्थ|छात्र|बच्च|सहपाठ|आवेदक|लड़क|बेट|चचेरे)", text))


def excluded_reference(text, role):
    if role not in ("son", "daughter"):
        return False
    return bool(re.search(r"\bmy " + role + r"\b.*\bnot (?:for )?my (?:daughter|son|niece|nephew|cousin)\b", text))


def incidental(text, role):
    if role not in {"son", "daughter"}:
        return False
    if re.search(r"\bmy [\w-]+ (?:is )?(?:helping|assisting|advising) my " + role + r"\b", text):
        return True
    return bool(re.search(r"\b(?:brother|sister|teacher|father|mother|cousin|niece|nephew|aunt|uncle) (?:helped|taught|advised) my "
                          + role + r"\b", text))


def beneficiary_change(text, role):
    text = applicant_clause(text, role)
    if additional_applicant(text, role):
        return True
    text = re.sub(r"\bnot (?:for )?my (?:daughter|son|niece|nephew|cousin)\b", "", text)
    if re.search(r"\b(?:my|our) (?!son\b|daughter\b|child\b|kid\b|student\b)[\w-]+ (?:also )?"
                 r"(?:needs?|wants?|seeks?|would like) (?:a |the |this |some )?(?:same |financial )?"
                 r"(?:scholarship|help|assistance|aid)|\b(?:another|second) applicant\b", text):
        return True
    if re.search(r"\b(?:twins|siblings|both kids|my children|two students|both boys|both girls|other child|other kid|second child|both of them)\b|जुड़वां|दोनों बच्चे", text):
        return True
    if re.search(r"\b(?:my|our) (?:[\w-]+ ){0,2}(?:niece|nephew|cousin|grandchild|granddaughter|grandson|ward|stepchild|stepson|stepdaughter|pupil|sibling|foster child|godchild|friend|relative|neighbour|neighbor)\b|भतीज|भांज|bhatij|bhanj", text) and not incidental(text, role):
        return True
    if re.search(r"\b(?:for|about) (?:my|our) (?!son\b|daughter\b|family\b|income\b|school\b|application\b|admission\b|certificate\b|class\b|documents?\b|child\b|kid\b|student\b)[a-z-]+(?: too| also)?$", text):
        return True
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
    return bool((role == "son" and re.search(r"\b(?:she|her)\b", text))
                or (role == "daughter" and re.search(r"\b(?:he|him)\b", text))
                or re.search(r"\b(?:they|them) (?:also |too|both|apply|qualify|need)", text))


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
    if re.search(r"eligib|qualif|previously|last year|already renewed|पात्र|पिछले साल|pehle .*li thi|applied before|used to", text):
        return "ask"
    if re.search(r"renewal nahi hui|difference|फर्क|nahi pata|not sure|which | या | ya | or |^is |^what |^how ", text):
        return "ask"
    text = re.split(r"\b(?:but now|now|ab)\b|अब ", text)[-1]
    text = re.sub(r"(?:not (?:applying for )?|instead of )(?:fresh|renewal)|(?:fresh|renewal) (?:nahi|नहीं)", "", text)
    options = set(re.findall(r"\b(fresh|renewal)\b", text))
    return options.pop() if len(options) == 1 else "ask"


def india_today():
    return datetime.now(timezone(timedelta(hours=5, minutes=30))).date()


def end_date(text, today):
    """Parse the end clause only. Never take an issue date as an expiry."""
    marker = re.search(r"valid(?:ity)? (?:up to|until|till|through|ends? on)|expires?|expiry|expired|runs out|समाप्त|खत्म|तक वैध", text)
    if not marker:
        return None
    tail = text[marker.end():]
    if not re.search(r"[\d]|today|tomorrow|yesterday|aaj|आज|last year", tail) and not re.search(r"issu|renew|जारी", text):
        tail = text
    dates = re.findall(r"\b\d{4}-\d\d-\d\d\b", tail)
    if len(dates) == 1:
        try:
            return date.fromisoformat(dates[0])
        except ValueError:
            return None
    if dates:
        return None
    for pattern, offset in [(r"yesterday", -1), (r"today|aaj|आज", 0), ("tomorrow", 1)]:
        if re.search(pattern, tail):
            return today + timedelta(days=offset)
    return None


def validity(text, today=None):
    today = today or india_today()
    if re.search(r"not (?:yet )?expired|expire[d]? nahi|(?:समाप्त|खत्म) नहीं", text):
        return "not_expired"
    if re.search(r"not valid|invalid|अवैध|वैध नहीं|valid nahi|no longer valid|not .*until", text):
        return "unclear"
    if day := end_date(text, today):
        return "future" if day > today else "expired" if day < today else "today"
    if re.search(r"(?:valid|expir).*?(?:last (?:year|week|month)|previous year)|was valid last", text):
        return "expired"
    if re.search(r"valid (?:from|since)|\d[/.-]\d.*(?:valid|expir)|(?:valid|expir).*\d[/.-]\d", text):
        return "unclear"
    if re.search(r"valid (?:until|through|till|up to)|was valid|तक वैध", text):
        return "future" if re.search(r"next (?:year|month|week)", text) else "unclear"
    if re.search(r"\bvalid\b|वैध", text):
        return "valid"
    if not re.search(r"expir|समाप्त|खत्म|out of date|runs out", text):
        return ""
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
    if re.search(r"not (?:yet )?available|not have|unavailable|do not have|without|missing|lost|nahi|नहीं|खो ग|kho gay|never received|(?:have|has) no |not received|^no |^na |^न ", text):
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

    if re.search(r"^(?:if|do|can|did|would|could|will|kya) |\?|क्या", text):
        return [(k, "") for k in keys(text)]
    if len(keys(text)) < 2:
        return [(k, text) for k in keys(text)]
    if re.search(r"neither .* nor |^na .* na |^न .* न ", text):
        return [(k, "missing") for k in keys(text)]
    parts = re.split(r"\s+(?:but|and|par|aur|lekin|लेकिन|पर|और)\s+|[,;]", text)
    if re.fullmatch(r"(?:i|we) have (?:an? |my |the )?[\w ]+ and (?:an? |my |the )?[\w ]+", text):
        if all(any(re.fullmatch(r"(?:i have |we have )?(?:an? |my |the )?(?:" + pattern + ")", part)
                   for pattern, *_ in documents.values()) for part in parts):
            return [(k, "reported available") for k in keys(text)]
    return [(k, part.strip() if len(keys(part)) == 1 else "") for part in parts for k in keys(part)]
