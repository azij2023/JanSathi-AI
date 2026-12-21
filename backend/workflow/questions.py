"""Question selection never interprets a policy condition."""
from backend.knowledge.graph_queries import get_service_requirements, get_supporting_sources
from .state import Turn

FIELD = {"annual_family_income": "income_amount", "previous_marks": "marks_percentage"}
LABELS = {
    "education_level": ("education level", "शिक्षा स्तर", "class"),
    "student_status": ("student status", "विद्यार्थी की स्थिति", "student status"),
    "marks_percentage": ("marks (%)", "अंक (%)", "marks (%)"),
    "income_amount": ("income", "आय", "income"),
    "income_period": ("income period", "आय की अवधि", "income period"),
    "income_owner": ("income owner", "आय किसकी है", "income owner"),
    "beneficiary": ("beneficiary", "लाभार्थी", "beneficiary"),
    "completed_education_level": ("completed class", "पूरी की गई कक्षा", "completed class"),
}
HINGLISH = {"education_level": "Student abhi kis class mein hai?",
            "income_amount": "Parivaar ki saalana income kitni hai?",
            "marks_percentage": "Pichhli exam mein kitne percent marks aaye?",
            "student_status": "Student enrolled hai, apply kar raha hai ya guardian ki care mein hai?"}


def local(t, en, hi, mix):
    return (en, hi, mix)[("en", "hi", "hinglish").index(t.preferred_language)]


def describe(t, values):
    return "; ".join(f"{local(t, *LABELS[k])}: {v}" for k, v in values.items() if k in LABELS)


def ask(t, field, question, reason=""):
    t.confirmation_fields = []
    t.pending_field, t.pending_question = field, question
    t.assistant_response = question
    t.clarification_reason = reason
    t.clarification_required = bool(reason)
    t.response_type = "clarification" if reason else "follow_up_question"
    t.workflow_status = "waiting"


def clarify(t):
    key = next(iter(t.conflicting_facts))
    proposed = t.conflicting_facts[key]
    if key == "beneficiary":
        question = local(t, "Start over for another person?", "दूसरे व्यक्ति के लिए फिर से शुरू करें?",
                         "Doosre person ke liye phir se shuru karein?")
    elif proposed:
        details = describe(t, proposed)
        question = local(t, f"Use this update: {details}?", f"यह बदलाव सही है: {details}?",
                         f"Yeh update sahi hai: {details}?")
    else:
        label = local(t, *LABELS.get(key, ("value", "जानकारी", "value")))
        question = local(t, f"Please clarify: {label}?", f"कृपया स्पष्ट करें: {label}?",
                         f"Please clarify karein: {label}?")
    ask(t, key, question, "conflicting_values")


def select(t: Turn):
    requirements = get_service_requirements(t.selected_service_id)
    t.required_fields, t.missing_fields = [], []
    questions = {}
    identifiers = {}
    for r in requirements:
        key = FIELD.get(r["field_name"], r["field_name"])
        if r.get("condition") or r.get("applicable_when"):
            t.deferred_fields.add(key)
            continue
        if not r["mandatory"]:
            continue
        t.required_fields.append(key)
        if key not in t.collected_facts or key in t.uncertain_facts:
            t.missing_fields.append(key)
        q = r["clarification_question"]
        questions[key] = local(t, q["en"], q["hi"], HINGLISH.get(key, q["en"]))
        identifiers[key] = r["requirement_id"]
    if t.conflicting_facts:
        clarify(t)
        return
    for key in t.missing_fields:
        if key not in t.deferred_fields:
            for s in get_supporting_sources("requirement", identifiers[key]):
                if s["source_id"] not in t.retrieved_source_ids:
                    t.retrieved_source_ids.append(s["source_id"])
                    t.evidence_references.append((s["source_id"], s["page_number"], s["section_id"]))
            if key == "income_amount" and key in t.collected_facts:
                ask(t, key, local(t, "Is this annual family income?", "क्या यह परिवार की सालाना आय है?",
                                  "Kya yeh family ki saalana income hai?"), "income_scope")
                t.confirmation_fields = ["income_amount"]
            else:
                ask(t, key, questions[key])
            return
    t.pending_question = t.pending_field = ""
    t.workflow_status = "incomplete" if t.missing_fields or t.deferred_fields else "information_collected"
    t.response_type = "information_summary"
    t.assistant_response = local(t, "Information noted (not an assessment): ",
                                 "दर्ज जानकारी (आकलन नहीं): ", "Details note ki hain (assessment nahi): ")
    t.assistant_response += describe(t, t.collected_facts)
    if t.workflow_status == "incomplete":
        t.assistant_response += local(t, " Some details remain open.", " कुछ जानकारी बाकी है।", " Kuch details baaki hain.")
