"""Project the current question. Rebuild its choices inside the session transaction."""
from hashlib import sha256

from pydantic import BaseModel, ConfigDict, Field


class Selection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question_id: str = Field(pattern=r"^[0-9a-f]{24}$")
    value: str = Field(pattern=r"^[a-z_]{1,32}$")


class Option(BaseModel):
    value: str
    label: str


class Expected(BaseModel):
    question_id: str
    field: str
    kind: str
    attempts: int
    revision: int | None
    confirmations: list[str]
    options: list[Option]


class StaleChoice(Exception):
    pass


# Canonical input is server-owned. UI labels never flow into extraction.
CHOICES = {
    "edit_income": ("edit income", "Edit income", "आय बदलें", "Income badlein"),
    "cancel_income": ("cancel income", "Cancel", "रद्द करें", "Cancel karein"),
    "current_applicant": ("current applicant", "This student", "इसी विद्यार्थी के", "Isi student ke"),
    "other_applicant": ("another applicant", "Another person", "किसी और के", "Kisi aur ke"),
    "cancel_marks": ("cancel correction", "Cancel correction", "बदलाव रद्द करें", "Badlav cancel karein"),
    "confirm_missing_income": ("confirm missing income", "Yes, income certificate missing",
                               "हाँ, आय प्रमाण पत्र नहीं है", "Haan, aay pramaan patra nahi hai"),
    "cancel_certificate": ("cancel certificate", "Cancel", "रद्द करें", "Cancel karein"),
    "type_marks": ("custom marks reply", "Type another answer", "अपना उत्तर लिखें", "Apna jawab likhein"),
    "class_ten": ("class 10", "Class 10", "कक्षा 10", "Class 10"),
    "original_year": ("return to original year", "Return to my year", "मूल वर्ष पर लौटें", "Pehle wala year"),
    "same_student": ("continue current student", "Continue this case", "इसी केस में रहें", "Isi case ko jaari rakhein"),
    "fresh": ("fresh", "Fresh", "नया", "Fresh"),
    "renewal": ("renewal", "Renewal", "नवीनीकरण", "Renewal"),
    "wb_school": ("school in west bengal", "School in West Bengal", "पश्चिम बंगाल का स्कूल", "West Bengal mein school"),
    "other_school": ("school outside west bengal", "School elsewhere", "दूसरे राज्य में", "Doosre state mein"),
    "doc_unknown": ("unknown", "Unknown", "पता नहीं", "Pata nahi"),
    "west_bengal": ("west bengal", "West Bengal", "पश्चिम बंगाल", "West Bengal"),
    "other_state": ("other state", "Another state", "अन्य राज्य", "Doosra state"),
    "public_skip": ("skip for now", "Skip for now", "अभी छोड़ें", "Abhi chhodein"),
    "confirm_details": ("yes","Confirm details","विवरण सही हैं","Details sahi hain"),
    "edit": ("edit information","Edit details","विवरण सुधारें","Details badlein"),
    "review": ("review details","Review details","विवरण देखें","Details dekhein"),
    "summary": ("prepare summary","Prepare summary","सारांश बनाएं","Summary banayein"),
    "continue": ("continue conversation","Continue conversation","बात जारी रखें","Baat jaari rakhein"),
    "study_status": ("update school status","School attendance","स्कूल की स्थिति","School ka status"),
    "education": ("update education","Update class","कक्षा बदलें","Class badlein"),
    "beneficiary": ("change beneficiary","Change person","व्यक्ति बदलें","Vyakti badlein"),
    "owner": ("change income owner","Whose income","किसकी आय","Kiski income"),
    "period": ("change income period","Income period","आय की अवधि","Income period"),
    "family": ("family","Family","परिवार","Parivaar"),
    "personal": ("personal","Personal","व्यक्तिगत","Personal"),
    "yes": ("yes", "Yes", "हाँ", "Haan"),
    "correct": ("yes", "Yes, correct", "हाँ, सही है", "Haan, sahi hai"),
    "no": ("no", "No", "नहीं", "Nahi"),
    "change_income": ("no", "Change income", "आय बदलें", "Income badlein"),
    "change_marks": ("no", "Correct marks", "अंक सुधारें", "Marks sudhaarein"),
    "unknown": ("not sure", "Not sure", "पता नहीं", "Pata nahi"),
    "enrolled": ("enrolled", "Already enrolled", "अभी पढ़ रहे हैं", "Abhi padh rahe hain"),
    "applying": ("applying", "Applying for admission", "प्रवेश के लिए आवेदन", "Admission ke liye apply kar rahe hain"),
    "not_enrolled": ("not enrolled", "Not currently enrolled", "दाखिला नहीं है", "Admission nahi hai"),
    "waiting": ("admission pending", "Waiting for admission", "प्रवेश का इंतज़ार", "Admission ka intezaar"),
    "available": ("available", "Available", "है", "Mere paas hai"),
    "missing": ("missing", "Missing", "नहीं है", "Nahi hai"),
    "pending": ("pending", "Applied for", "आवेदन किया है", "Apply kiya hai"),
    "expired": ("expired", "Expired", "अवधि समाप्त", "Expire ho gaya"),
    "another": ("another document", "Another document", "दूसरा दस्तावेज़", "Doosra document"),
    "monthly": ("monthly", "Monthly", "मासिक", "Har mahine"),
    "annual": ("annual", "Annual", "सालाना", "Saalana"),
    "weekly": ("weekly", "Weekly", "साप्ताहिक", "Har hafte"),
    "daily": ("daily", "Daily", "रोज़", "Roz"),
    "self": ("for myself", "Myself", "अपने लिए", "Apne liye"),
    "other": ("someone else", "Someone else", "कोई और", "Koi aur"),
    "son": ("my son", "My son", "मेरा बेटा", "Mera beta"),
    "daughter": ("my daughter", "My daughter", "मेरी बेटी", "Meri beti"),
    "school": ("school fees", "School fees", "स्कूल की फीस", "School ki fees"),
    "actual": ("actual marks", "Actual marks", "प्राप्त अंक", "Asli marks"),
    "target": ("target", "Target", "लक्ष्य", "Target"),
}


def choices(state):
    key = state.pending_field
    proposal = state.conflicting_facts.get(key)
    if key == "semantic_review":
        return "confirmation", ["confirm_details", "no", "unknown"]
    if key == "spoken_income":
        return "confirmation", ["yes", "no", "edit_income", "unknown", "cancel_income"]
    if key == "spoken_edit":
        return key, ["cancel_income"]
    if state.income_draft and key in {"income_period", "income_owner"}:
        options = ["annual", "monthly"] if key == "income_period" else ["family", "personal"]
        return key, options + ["unknown", "cancel_income"]
    if key == "details":
        return "confirmation", ["confirm_details","edit","summary","continue"]
    if key == "actions":
        return key, ["review","edit","summary","continue"]
    if key == "edit_details":
        return key, ["change_income","change_marks","education","study_status","beneficiary","period","owner","continue"]
    if key == "proof_candidate":
        return "document_identity", ["yes", "no", "another", "unknown"]
    if key == "status_candidate":
        return "status_confirmation", ["yes", "no", "unknown"]
    if proposal:
        kind = "currency_confirmation" if "currency_candidate" in proposal else "correction_confirmation"
        return kind, ["yes", "no", "unknown"]
    if key == "beneficiary" and not state.confirmation_fields:
        return key, ["self", "son", "daughter", "other"]
    if proposal is not None:
        return "correction", []
    if state.confirmation_fields or key == "exam_context":
        change = {"income_amount":"change_income", "marks_percentage":"change_marks"}.get(key,"no")
        if "conversion_confirmed" in state.confirmation_fields:
            change = "no"
        return "confirmation", ["correct", change, "unknown"]
    if key == "public_marks":
        options = {"owner": ["current_applicant", "other_applicant"], "exam": ["class_ten"]}
        return key, options.get(state.marks_stage, []) + ["cancel_marks", "type_marks"]
    if key == "public_inquiry":
        return key, ["original_year"] if state.public_year else []
    if key == "public_person":
        return key, ["same_student"]
    if key == "public_certificate":
        confirm = {"missing_income": ["confirm_missing_income"], "income": ["yes"]}
        options = confirm.get(state.certificate_stage, [])
        return key, options + (["another"] if options else []) + ["unknown", "cancel_certificate"]
    if key == "public_document":
        extra = ["cancel_certificate"] if state.certificate_stage == "status" else []
        return key, ["available", "missing", "pending", "expired", "doc_unknown"] + extra
    if key == "public_route":
        return key, ["fresh", "renewal", "public_skip"]
    if key == "public_institution":
        return key, ["wb_school", "other_school", "public_skip"]
    if key == "public_domicile":
        return key, ["west_bengal", "other_state", "public_skip"]
    if key in {"public_year", "public_board"}:
        return key, ["public_skip"]
    if key.startswith("document:"):
        return "document_availability", ["available", "missing", "pending", "expired", "unknown"]
    if key == "student_status":
        return key, ["enrolled", "applying", "waiting", "not_enrolled", "unknown"]
    if key == "income_period":
        return key, ["monthly","annual","weekly","daily","unknown"]
    if key == "income_owner" and not state.interactive and not state.selected_service_id:
        return key, ["family","personal","unknown"]
    if key in {"income_owner","academic_record_state"}:
        return key, ["yes","no","unknown"]
    if key == "support":
        return "service_selection", ["school"]
    if key == "percentage_meaning":
        return key, ["actual","target","unknown"]
    return key or "free_text", []


def expected(state, revision=None):
    if not state.pending_question or not state.pending_field:
        return None
    kind, keys = choices(state)
    index = {"en":1,"hi":2,"hinglish":3}[state.preferred_language]
    identity = (state.knowledge_mode, state.public_version, state.interactive, state.session_id, state.turn_id, state.pending_field, kind, tuple(keys),
                state.preferred_language, revision)
    if state.review:
        identity += (state.review.model_dump_json(), tuple(sorted(state.confirmed_facts)))
    return Expected(question_id=sha256(str(identity).encode()).hexdigest()[:24],
                    field=state.pending_field, kind=kind, attempts=state.question_attempts,
                    confirmations=state.confirmation_fields, revision=revision,
                    options=[Option(value=k,label=CHOICES[k][index]) for k in keys])


def resolve(state, selection, revision=None):
    question = expected(state, revision)
    if (not question or question.question_id != selection.question_id
            or selection.value not in {o.value for o in question.options}):
        raise StaleChoice
    if question.field=="edit_details":
        if selection.value=="change_income":
            return "change income"
        if selection.value=="change_marks":
            return "correct marks"
    return CHOICES[selection.value][0]
