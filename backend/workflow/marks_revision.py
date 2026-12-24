"""Resolve a proposed replacement before touching a student's recorded score."""
import re

from backend.intelligence.semantics import RESULTS, percentages
from backend.intelligence.normalization import has_correction_cue
from .questions import local

FIELD = "marks_percentage"
RESULT = r"\b(?:marks?|score[ds]?|result|ank|got|obtained|secured|received|aaye|mile)\b|अंक|मार्क्स|मिले"
EXAM = re.compile(r"(?:class|grade|कक्षा)\s*(\d+)|(\d+)(?:th|वीं)|दसवीं|दसवी|dasv[iy]n|dasvi\b|tenth")
OWNER = r"\bmy (?:own )?(?:marks|score|result)|\bi (?:scored|got)|mere (?:ank|marks)|मेरे (?:अपने )?अंक"

# Speech transcripts often omit the final question mark. Evaluate modality before
# a percentage can reach either the revision path or the general fact merger.
NON_ASSERTION = re.compile(
    r"\b(?:if|suppose|supposing|imagine|would|could|might|may|maybe|perhaps|possibly|"
    r"probably|guess|think|unsure|whether|hypothetical|target|aims?|wants?|needs?|qualify|"
    r"hopes?|expect(?:s|ed)?|refuse|decline|uncertain|lagta hai|mat badlo|pata nahi|"
    r"required|minimum|cutoff|threshold|attendance|agar|yadi|shayad|chahiye|hote|hoti)\b|"
    r"^(?:can|should|what|how|is|are|did|does|do|will|kya)\b|"
    r"लगता है|पता नहीं|मत बदल|अगर|यदि|शायद|मान लो|मान लें|ज़रूरत|चाहिए|क्या|होते|होती|उपस्थिति|लक्ष्य|ज़रूरी|न्यूनतम|not sure|not certain"
)
CANCEL_REQUEST = re.compile(
    r"(?:(?:please|kindly|कृपया|kripya)[, ]+)?"
    r"(?:(?:बदलाव|सुधार) )?(?:cancel|रद्द|रहने दें|never mind)"
    r"(?: (?:the |this )?(?:change|correction|update|karo|kar do|kijiye|करें|कर दो))?"
    r"(?:[, ]+(?:please|thanks|धन्यवाद))?"
)


def ownership_reply(text, child):
    # Require an answer about ownership. A relationship inside a request,
    # document observation or other sentence does not bind the pending score.
    person = rf"(?:{child}|child|bachche|बच्चे)"
    return bool(re.fullmatch(
        rf"(?:(?:yes|haan|हाँ)[, ]+)?(?:(?:i meant|i mean|for|those are|these are|"
        rf"they are|it was|it is|mera matlab|ये|यह|मैं)[, ]+)?"
        rf"(?:(?:my|our|meri|mere|mera|apne|मेरी|मेरे|अपने) )?{person}"
        rf"(?:'s)?(?: (?:marks|score|result|ke marks|के अंक|के|ke))?"
        rf"(?: (?:hain|the|हैं|थे|se hai|की बात कर रहा हूँ|की बात कर रही हूँ))?", text
    )) or text == "current applicant"


def clear(t):
    t.marks_stage = ""
    t.proposed_marks = None


def prompt(t):
    score = t.proposed_marks
    if t.marks_stage == "value" or score is None:
        return local(t, "Which single percentage belongs to this student's exam?",
                     "इस विद्यार्थी की परीक्षा का एक सही प्रतिशत बताएं।",
                     "Is student ka sahi exam percentage batayein.")
    if t.marks_stage == "exam":
        return local(t, f"Was {score:g}% for Class 10? Type Class 10 or cancel.",
                     f"क्या {score:g}% कक्षा 10 के हैं? कक्षा 10 लिखें या रद्द करें।",
                     f"Kya {score:g}% Class 10 ke hain? Class 10 likhein ya cancel karein.")
    exam = t.collected_facts.get("previous_exam_level", "")
    daughter = t.collected_facts.get("beneficiary") == "daughter"
    child = "daughter" if daughter else "son"
    relation = "आपकी बेटी" if daughter else "आपके बेटे"
    student = "aapki beti" if daughter else "aapke bachche (bete)"
    return local(t, f"Is {score:g}% your {child}’s {exam} result or someone else’s?",
                 f"{score:g}% {relation} के {exam} के अंक हैं या किसी और के?",
                 f"{score:g}% {student} ke {exam} ke marks hain ya kisi aur ke?")


def commit(t):
    facts = t.collected_facts
    old = facts[FIELD]
    if facts.get("previous_exam_level") is None:
        facts["previous_exam_level"] = "Class 10"
        facts["marks_context"] = "previous"
        t.fact_provenance["previous_exam_level"] = t.turn_id
    if old != t.proposed_marks:
        facts[FIELD] = t.proposed_marks
        t.fact_provenance[FIELD] = t.turn_id
        t.correction_history.append((FIELD, old, t.proposed_marks, t.turn_id))
        t.corrected_fields.add(FIELD)
        t.changed.add(FIELD)
    t.uncertain_facts.discard(FIELD)
    t.confirmed_facts.add(FIELD)
    t.invalidate_assessments()
    clear(t)
    return "updated"


def handle(t, text):
    facts = t.collected_facts
    role = facts.get("beneficiary")
    if role not in {"son", "daughter", "self"} or FIELD not in facts:
        return None
    if t.marks_stage and CANCEL_REQUEST.fullmatch(text) and "?" not in t.current_message:
        clear(t)
        return "cancelled"
    if t.marks_stage and (text == "another applicant" or re.search(
            r"(?:those|these) are my (?:marks|scores?|result)\b|my own|मेरे अपने|mere khud|another (?:child|student)|someone else", text)):
        clear(t)
        return "separate"
    child = {"daughter":r"\b(?:daughter|her|beti)\b|बेटी",
             "son":r"\b(?:son|his|beta|bete)\b|बेट[ेा]", "self":OWNER}[role]
    declared = bool(re.search(child, text) or text == "current applicant" or
                    re.search(r"my child|mere bachche|अपने बच्चे", text))
    if re.search(r"\bnot (?:my )?(?:" + child + ")", text):
        declared = False
    exam = EXAM.search(text)
    previous = facts.get("previous_exam_level")
    if t.marks_stage == "exam" and re.fullmatch(r"(?:class|कक्षा)\s*10", text):
        return commit(t)
    items = percentages(text)
    if items:
        # Never fall through to the general merger with a non-result percentage.
        bare = all(x.kind == "ambiguous" for x in items)
        result_context = (re.search(RESULT, text) or exam or has_correction_cue(text)
                          or t.marks_stage == "value")
        if ("?" in t.current_message or NON_ASSERTION.search(text)
                or (bare and not result_context)
                or any(x.kind not in RESULTS | {"ambiguous", "superseded"} for x in items)):
            return "clarify" if t.marks_stage else "unchanged"
    if not items and not t.marks_stage:
        return None
    if FIELD in t.conflicting_facts:
        return None
    level = "Class " + (exam[1] or exam[2] or "10") if exam else None
    if len(set(EXAM.findall(text))) > 1 or previous not in (None, "Class 10") or level not in (None, "Class 10"):
        clear(t)
        t.marks_stage = "value"
        return "clarify"
    if not items:
        if (t.marks_stage != "owner" or "?" in t.current_message
                or not ownership_reply(text, child)):
            return "clarify"
    else:
        # Never resolve a choice between scores by taking the first or last number.
        values = [float(x.mention.value) for x in items]
        if len(values) == 2 and values[1] == facts[FIELD] and re.search(
                r"\bnot\b|\bnahi\b|नहीं", text) and not re.search(r"\bor\b|\bya\b|या ", text):
            if re.search(r"\bnot\s*$",text[:items[0].mention.start]):
                values = []
            else:
                values.pop()
        elif re.search(r"\bnot\b|nahi|नहीं", text):
            values = []
        if len(values) != 1:
            clear(t)
            t.marks_stage = "value"
            return "clarify"
        t.proposed_marks = values[0]
        # A bare correction can refer to the recorded field. Possessives need an owner.
        neutral = (has_correction_cue(text) and not t.marks_stage
                   and not re.search(r"\b(my|i|mine|his|her|their|mere|meri|mera|our)\b|मेर|उसके|'s", text))
        if role == "self" and re.search(r"\b(?:her|his|their)\b", text):
            clear(t)
            return "separate"
        if role != "self" and (re.search(OWNER, text) or (not declared and not neutral)):
            t.marks_stage = "owner"
            return "clarify"
    if not previous and not level:
        t.marks_stage = "exam"
        return "clarify"
    return commit(t)
