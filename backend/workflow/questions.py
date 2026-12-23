"""Question selection never interprets a policy condition."""
from backend.knowledge.graph_queries import get_service_requirements, get_supporting_sources
from .state import Turn

from backend.policy.conditions import FIELD
from backend.policy.schemas import Status, Truth
LABELS = {
    "age": ("age", "उम्र", "umar"),
    "cgpa": ("CGPA", "सीजीपीए", "CGPA"),
    "previous_class": ("past class", "पुरानी कक्षा", "pehle ki class"),
    "intended_education_level": ("planned class", "नियोजित कक्षा", "aage ki class"),
    "education_stage": ("education stage", "शिक्षा का स्तर", "education stage"),
    "academic_year": ("year of study", "पढ़ाई का वर्ष", "padhai ka saal"),
    "semester": ("semester", "सेमेस्टर", "semester"),
    "course": ("course", "पाठ्यक्रम", "course"),
    "previous_exam_level": ("previous exam class", "पिछली परीक्षा की कक्षा", "pichhli exam ki class"),
    "education_level": ("education level", "शिक्षा स्तर", "class"),
    "guardian_care": ("guardian care", "अभिभावक की देखरेख", "guardian ki dekhrekh"),
    "admission_context": ("admission history", "प्रवेश की स्थिति", "admission ki jaankari"),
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
    if key == "income_amount" and "currency_candidate" in proposed:
        whole, _, fraction = str(proposed["currency_candidate"]).partition(".")
        parts = [whole[-3:]]
        whole = whole[:-3]
        while whole:
            parts.insert(0, whole[-2:])
            whole = whole[:-2]
        amount = ",".join(parts) + ("." + fraction if fraction else "")
        question = local(t, f"I heard {amount}. Did you mean Indian rupees?",
                         f"मैंने {amount} सुना। क्या आपका मतलब भारतीय रुपये है?",
                         f"Maine {amount} suna. Kya aap Indian rupees keh rahe hain?")
    elif key == "income_amount" and not proposed:
        question = local(t, "Please enter the income in Indian rupees using digits.",
                         "कृपया आय भारतीय रुपये में अंकों में लिखें।",
                         "Income amount Indian rupees mein digits mein likh sakte hain?")
    elif key == "beneficiary" and not proposed:
        question = local(t, "Whose details should we use?", "किसकी जानकारी दर्ज करनी है?",
                         "Kiski details use karein?")
    elif key == "beneficiary":
        question = local(t, "Start over for another person?", "दूसरे व्यक्ति के लिए फिर से शुरू करें?",
                         "Doosre person ke liye phir se shuru karein?")
    elif key == "education_level" and not proposed:
        question = local(t, "Which class is the student in now?", "अभी किस कक्षा में पढ़ रहे हैं?",
                         "Abhi kaunsi class mein hain?")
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
    assessments = {a.requirement_id: a for a in t.requirement_assessments}
    for r in requirements:
        key = FIELD.get(r["field_name"], r["field_name"])
        assessed = assessments.get(r["requirement_id"])
        if assessed and (assessed.applicability_status != Truth.TRUE or
                         assessed.assessment_status == Status.NOT_APPLICABLE):
            continue
        if not r["mandatory"]:
            continue
        t.required_fields.append(key)
        if key not in t.collected_facts or key in t.uncertain_facts or (
            assessed and assessed.assessment_status == Status.CLARIFICATION_REQUIRED
        ):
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
            if key == "income_amount" and t.collected_facts.get("income_approximate"):
                ask(t, key, local(t, "What is the exact annual family income?",
                                  "परिवार की सही सालाना आय कितनी है?", "Exact annual family income kitni hai?"),
                    "exact_income")
            elif key == "income_amount" and t.collected_facts.get("income_period") == "monthly" and (
                t.collected_facts.get("income_owner") == "family"
            ):
                ask(t, key, local(t, "May I multiply the monthly family income by twelve for a full year?",
                                  "क्या पूरे साल के लिए मासिक पारिवारिक आय को बारह से गुणा करूँ?",
                                  "Saal bhar ke liye monthly family income ko twelve se multiply karun?"),
                    "confirm_conversion")
                t.confirmation_fields = ["conversion_confirmed"]
            elif key == "income_amount" and key in t.collected_facts:
                ask(t, key, local(t, "Is this annual family income?", "क्या यह परिवार की सालाना आय है?",
                                  "Kya yeh family ki saalana income hai?"), "income_scope")
                t.confirmation_fields = ["income_amount"]
            else:
                if key == "student_status" and t.interactive:
                    from .recovery import status_question
                    ask(t, key, status_question(t))
                else:
                    ask(t, key, questions[key])
            return
    if "academic_record_state" in t.policy_missing_fields and "academic_record_state" not in t.deferred_fields:
        ask(t, "academic_record_state", local(t, "Is the academic record unclear?",
            "क्या शैक्षणिक रिकॉर्ड अस्पष्ट है?", "Kya academic record unclear hai?"), "record_state")
        return
    t.pending_question = t.pending_field = ""
    t.workflow_status = "incomplete" if t.missing_fields or t.deferred_fields or t.policy_missing_fields else "information_collected"
    t.response_type = "information_summary"
    t.assistant_response = local(t, "Information noted (not an assessment): ",
                                 "दर्ज जानकारी (आकलन नहीं): ", "Details note ki hain (assessment nahi): ")
    t.assistant_response += describe(t, t.collected_facts)
    if t.workflow_status == "incomplete":
        t.assistant_response += local(t, " Some details remain open.", " कुछ जानकारी बाकी है।", " Kuch details baaki hain.")
