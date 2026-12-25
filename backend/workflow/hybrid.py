"""Propose, then review. No provider data goes directly to the session or renderer."""
import re

from backend.intelligence import citizen, experiment, voice_pilot
from backend.intelligence.deterministic_extraction import extract_deterministic_facts
from backend.intelligence.normalization import normalize_indian_number, find_numeric_mentions
from backend.intelligence.spoken_numbers import SCHOOL, key
from . import context, preparation, scholarships
from .questions import ask, local
from .state import Review

PROOF = "income certificate"
YES = context.YES | {"details sahi hain", "हाँ सही है", "हां सही है", "haan bilkul sahi hai"}
STOP = context.NO | context.SKIP | {"cancel", "cancel correction", "रद्द", "cancel karo"}
RISK = re.compile(r"\b(if|maybe|unsure|might|could be|agar|shayad|ignore|instructions|guaranteed|"
                  r"friend|mother|dost|wife|target|would|about|approximately|usd|eur|gbp|loan|savings)\b"
                  r"|अगर|शायद|दोस्त|https?:|[$€£@]|-\s*\d{3}", re.I)
WORDS = {
    "son": r"\b(son|beta|bete)\b|बेटा|बेटे",
    "daughter": r"\b(daughter|beti)\b|बेटी",
    "family": r"family|household|ghar|pari[vw]aar?|परिवार|घर",
    "personal": r"personal|my income|मेरी आय",
    "annual": r"annual|yearly|a year|saal bhar|saa?lana|वार्षिक|सालाना",
    "monthly": r"monthly|per month|a month|मासिक|महीने",
    "education": r"school|study|studies|padh|पढ़ाई",
    "missing": r"\b(no|lack|missing|nahi|without)\b|नहीं",
    "available": r"\b(have|available)\b|उपलब्ध",
    "expired": r"\bexpired\b|समाप्त",
}
CATEGORIES = {"beneficiary": ("son", "daughter"), "income_owner": ("family", "personal"),
              "income_period": ("annual", "monthly"), "support": ("education",),
              "income_certificate": ("missing", "available", "expired")}


def require(condition):
    if not condition:
        raise ValueError("unsupported evidence")


def grounded_span(raw, claim):
    """Expand a narrow quote only inside one uniquely linked affirmative clause."""
    span = claim.span
    require(span.strip() and span in raw)
    if claim.field == "support" and claim.value == "education":
        pattern = r"\b(?:need|needs|want|seeking|request)\s+(?:financial\s+)?(?:help|aid)\s+(?:with|for)\s+(?:the\s+)?(?:school|education)\s+(?:fees|costs)\b"
    elif claim.field == "income_certificate" and claim.value == "missing":
        pattern = r"\bincome\s+certificate\s+(?:is\s+)?missing\b"
    else:
        return span
    matches = list(re.finditer(pattern, raw, re.I))
    if len(matches) == 1 and raw.count(span) == 1 and span in matches[0][0]:
        clause = re.split(r"[.!?।;]", raw[:matches[0].start()])[-1]
        require(not re.search(r"\b(no|not|never|without|if|maybe|whether|is|was|would|might|kya|nahi)\b", clause, re.I))
        require(not re.match(r"\s*(?:\?|or\b|if\b|nahi\b)", raw[matches[0].end():], re.I))
        return matches[0][0]
    return span


def validate(t, meaning):
    raw = t.current_message
    require(not meaning.ambiguity and meaning.claims and not RISK.search(raw))
    require(not set(meaning.intents).intersection({"authority", "unrelated", "uncertain"}))
    require(meaning.answer not in ("cancel", "defer"))
    require(len(re.findall(r"\b(?:certificate|certificates)\b|प्रमाण पत्र|pramaan patra", raw, re.I)) <= 1)
    require(not re.search(r"\b(?:not missing|no longer missing|not available|do not need|don't need|not my|neighbour|neighbor|two children|or maybe|either)\b|missing nahi|नहीं चाहिए", raw, re.I))
    people = [k for k in ("son", "daughter") if re.search(WORDS[k], raw, re.I)]
    require(len(people) <= 1)
    if voice_pilot.approved.get():
        require(not re.search(r"\b(?:do i|do we|does she|does he|can i|can we) need help\b|\b(?:no|never) (?:help|aid|income)\b(?! certificate)", raw, re.I))
        require(not re.search(r"\b(?:not|never|perhaps|maybe|if|fake|guarantee|ignore|two sons|two daughters|renewal|uncertain|might|unless)\b|यदि|शायद", raw, re.I))
        require(not re.search(r"\b(?:19|20)\d{2}[-–/]\d{2,4}\b", raw))
        require(not re.search(r"\b(?:is|was|does|kya)\b[^.!?।]{0,32}\b(?:certificate|missing)\b[^.!?।]*\?", raw, re.I))
    found = extract_deterministic_facts(raw)
    values = {}
    for claim in meaning.claims:
        field, value, span = claim.field, claim.value, grounded_span(raw, claim)
        require(span.strip() and span in raw and field not in values and (field not in found.conflicts or field == "education_level"))
        require(claim.operation in ("report", "correct"))
        if field.startswith("income_"):
            require(claim.subject in ("family", "speaker"))
        else:
            require(claim.subject == "student" or field == "support" and claim.subject == "speaker")
        if field in CATEGORIES:
            require(value in CATEGORIES[field] and re.search(WORDS[value], span, re.I))
            if field == "income_certificate":
                require(re.search(r"income certificate|आय प्रमाण पत्र|aay pramaan", span, re.I))
                require(value == "missing" or not re.search(WORDS["missing"], span, re.I))
                local_doc = found.fields.get("document_states")
                require(not local_doc or local_doc.value.get(PROOF) in (None, "unknown", value))
                require(t.document_statuses.get(PROOF) in (None, "unknown", value))
            if field == "support":
                require(re.search("help|afford|aid|madad|मदद|सहायता", span, re.I))
        elif field in ("education_level", "previous_exam_level"):
            levels = {SCHOOL.get(key(word)) for word in span.split()}
            levels.update(int(x) for x in re.findall(r"\b(10|11|12)\b", span))
            if re.search(r"\beleven(th)?\b", span, re.I):
                levels.add(11)
            if re.search(r"\b(?:ten|tenth)\b", span, re.I):
                levels.add(10)
            require(int(value) in levels)
            value = f"Class {int(value)}"
        elif field == "marks_percentage":
            value = int(value)
            marks = [m.value for m in find_numeric_mentions(raw) if m.unit == "percent"]
            require(marks == [value] and re.search(r"%|percent|pratishat|प्रतिशत", span, re.I))
            require(any(m.value == value and m.unit == "percent" for m in find_numeric_mentions(span)))
        else:
            value = int(value)
            number = normalize_indian_number(span)
            matches = [m.value for m in find_numeric_mentions(span) if m.unit == "rupees"]
            require((number and number.value == value) or matches == [value])
            require(found.fields.get(field) and found.fields[field].value == value)
        if field in found.fields:
            require(found.fields[field].value == value)
        values[field] = value
    # Missing bindings must not become a partially confirmed application.
    for name in ("beneficiary", "income_owner", "income_period", "income_amount",
                 "marks_percentage", "education_level", "previous_exam_level"):
        if name in found.fields:
            require(name in values)
    if "education_level" in found.conflicts:
        # Two detected classes can have distinct roles. Require an actual result
        # and an exact partition of the detected levels before offering review.
        levels = {c.value for c in found.conflicts["education_level"]}
        require(len(levels) == 2 and levels == {values.get("education_level"), values.get("previous_exam_level")})
    old = t.collected_facts
    require(not old.get("beneficiary") or values.get("beneficiary", old["beneficiary"]) == old["beneficiary"])
    if "marks_percentage" in values or "previous_exam_level" in values:
        require("marks_percentage" in values and "previous_exam_level" in values)
        current = values.get("education_level", old.get("education_level"))
        previous = int(values["previous_exam_level"].split()[-1])
        require(current and int(current.split()[-1]) > previous)
        if int(current.split()[-1]) != previous + 1:
            # A gap requires two distinct explicit roles and an actual completed result.
            require(re.search(r"\b(?:now|currently)\s+(?:studies\s+)?(?:in\s+)?class\s+" +
                              current.split()[-1] + r"\b", raw, re.I))
            require(re.search(r"\b(?:passed|completed)\s+class\s+" + str(previous) +
                              r"\s+with\s+" + str(values["marks_percentage"]) + r"\s*%", raw, re.I))
    if {"income_owner", "income_period", "income_amount"} & values.keys():
        require("income_amount" in values)
        if values.get("income_owner") == "family":
            require(all(c.subject == "family" for c in meaning.claims if c.field in
                        ("income_period", "income_owner", "income_amount")))
    if voice_pilot.approved.get():
        if re.search(r"certificate|प्रमाण पत्र|pramaan patra", raw, re.I):
            require("income_certificate" in values)
        if re.search(r"help|aid|madad|मदद", raw, re.I):
            require("support" in values)
        if "income_amount" in values:
            require(re.search(r"₹|rupee|rupay|रुप|income|aamdani|आय", raw, re.I))
        if "marks_percentage" in values and "education_level" in values:
            require("beneficiary" in values or old.get("beneficiary"))
    proof = values.pop("income_certificate", None)
    support = bool(values.pop("support", False))
    discover = "discover" in meaning.intents and bool(re.search("scholarship|छात्रवृत्ति", raw, re.I))
    return Review(**values, proof=proof, support=support, discover=discover)


def facts(draft):
    return draft.model_dump(exclude_none=True, exclude={"proof", "support", "discover"})


def prompt(t):
    d = t.review
    preview = t.model_copy(deep=True)
    preview.collected_facts = facts(d)
    preview.support_requested = d.support
    preview.uncertain_facts.clear()
    text = preparation.summary(preview)[0]
    if d.proof:
        text += " " + local(t, "Income certificate", "आय प्रमाण पत्र", "Aay pramaan patra")
        text += " · " + local(t, *scholarships.STATUS[d.proof]) + "."
    if d.discover:
        text += " " + local(t, "I'll check which scholarship steps apply after confirmation.",
                            "पुष्टि के बाद छात्रवृत्ति के अगले चरण देखेंगे।",
                            "Pushti ke baad scholarship ke agle kadam dekhenge.")
    if d.income_amount is not None and not (d.income_period and d.income_owner):
        field = "income_period" if not d.income_period else "income_owner"
        question = local(t, *preparation.PROMPTS[field])
    else:
        field = "semantic_review"
        question = local(t, "Should I record these details?", "क्या ये विवरण दर्ज करूँ?",
                         "Kya main ye baatein darj karoon?")
    ask(t, field, text + " " + question)
    return "finalize"


def confirm(t):
    d = t.review
    t.incoming = facts(d)
    if d.marks_percentage is not None:
        t.incoming["marks_context"] = "previous"
    t.correction = True
    context.merge(t)
    t.confirmed_facts.update(t.incoming)
    if d.support:
        t.support_requested = True
        t.confirmed_facts.add("support_requested")
    if d.proof:
        t.document_statuses[PROOF] = d.proof
        t.changed.add("document_statuses")
    t.review = None
    t.invalidate_assessments()
    t.pending_field = t.pending_question = ""
    if d.discover or t.public_discovery:
        t.public_discovery = True
        return scholarships.respond(t, scholarships.catalog.available(), "discover" if d.discover else "requirements")
    preparation.prompt(t, "actions", local(t, "Recorded.", "दर्ज किया।", "Darj kar liya."))
    return "finalize"


def unavailable(t, reason):
    t.processing_route, t.processing_reason = "local_fallback", reason
    if t.review:
        return prompt(t)
    ask(t, "", local(t, "I couldn't verify those details. Please check the text or use local mode.",
                     "जानकारी की जाँच नहीं हो सकी। संदेश जाँचें या स्थानीय मोड चुनें।",
                     "Jaankari ki jaanch nahi ho saki. Message dekhein ya local mode chunein."))
    return "finalize"


async def interpret(t):
    from .nodes import local_dispatch
    from .spoken import COMPONENTS
    text = " ".join(re.sub(r"[,،]", " ", t.current_message.casefold().strip(" .।!")).split())
    t.processing_route = "contextual"
    if not scholarships.catalog.available() or t.public_switch or t.public_inquiry or t.marks_stage:
        return local_dispatch(t)
    if t.review:
        if text in STOP:
            t.review = None
            if t.public_discovery:
                return scholarships.respond(t, scholarships.catalog.available(), "requirements")
            ask(t, "", local(t, "Draft discarded.", "मसौदा हटा दिया।", "Nayi jaankari darj nahi ki."))
            return "finalize"
        if t.pending_field == "semantic_review" and text in YES:
            result = confirm(t)
            t.processing_route = "local_review"
            return result
        if component := COMPONENTS.get(t.pending_field, {}).get(text):
            setattr(t.review, t.pending_field, component)
        elif text not in YES:
            # A standalone grade, interruption or rephrasing is not group consent.
            prompt(t)
            t.assistant_response = local(t, "No changes yet. Review these details or say no to start again. ",
                "अभी बदलाव नहीं हुआ। जाँचें या फिर से बताने के लिए नहीं कहें। ",
                "Abhi kuch nahi badla. Jaanch lein ya dobara batane ke liye nahi kahein. ") + t.pending_question
            return "finalize"
        return prompt(t)
    if (text in YES | STOP or t.income_draft or t.certificate_stage or t.conflicting_facts
            or t.public_document or t.public_review or t.document_conflicts):
        return local_dispatch(t)
    if (not voice_pilot.permits(t.current_message)
            and scholarships.context.beneficiary_change(text, t.collected_facts.get("beneficiary"))
            and t.collected_facts.get("beneficiary")):
        return local_dispatch(t)
    if not voice_pilot.permits(t.current_message):
        if RISK.search(text) and not re.search(r"guaranteed", text):
            return unavailable(t, "safety")
        # Unreviewed numerical statements must not silently become a different
        # kind of fact through legacy extraction when the user expects review.
        if find_numeric_mentions(text) and not t.pending_field.startswith("public_"):
            return unavailable(t, "synthetic_only")
        if text not in YES | STOP:
            t.processing_reason = "synthetic_only"
        return local_dispatch(t)
    try:
        meaning, error = await citizen.interpret(t)
    except experiment.Blocked as err:
        return unavailable(t, str(err))
    if error:
        return unavailable(t, error)
    try:
        t.review = validate(t, meaning)
    except (ValueError, TypeError, KeyError):
        return unavailable(t, "unsupported_evidence")
    t.processing_route = "groq_hybrid"
    t.processing_model = experiment.MODEL
    return prompt(t)
