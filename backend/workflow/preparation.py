"""Personal preparation from volunteered facts. No catalog or policy dependencies."""
from decimal import Decimal

from .questions import LABELS, ask, local
from .recovery import sounds_enrolled, status_question
from .context import YES, NO, SKIP

REVIEW = {"review details", "prepare summary", "prepare my summary", "summary", "summary dikhao",
          "summarize my information", "what have i told you", "सारांश", "जानकारी दिखाएं"}
EDIT = {"edit information", "change it", "galat hai", "badalna hai", "गलत है"}
MENU = {"details", "actions", "edit_details"}
PROMPTS = {
    "details": ("Are these details correct?", "क्या ये विवरण सही हैं?", "Kya ye details sahi hain?"),
    "actions": ("You can review your summary or add more details.", "सारांश देखें या और जानकारी जोड़ें।",
                "Summary dekhein ya aur details jodein."),
    "edit_details": ("What would you like to change?", "आप क्या बदलना चाहते हैं?", "Kya badalna chahenge?"),
    "income_amount": ("What is the corrected income in rupees?", "सही आय कितने रुपये है?", "Sahi income kitne rupaye hai?"),
    "education_level": ("Which class is current?", "अभी कौन सी कक्षा है?", "Abhi kaunsi class hai?"),
    "marks_percentage": ("What percentage was obtained?", "कितने प्रतिशत अंक मिले?", "Kitne percent marks mile?"),
    "income_period": ("What period does this income cover?", "यह आय कितनी अवधि की है?", "Ye income kis period ki hai?"),
    "income_owner": ("Whose income is this?", "यह किसकी आय है?", "Ye kiski income hai?"),
    "beneficiary": ("Who needs help?", "मदद किसे चाहिए?", "Kise madad chahiye?"),
}
VALUES = {
    "son": ("your son", "आपका बेटा", "aapka beta"),
    "daughter": ("your daughter", "आपकी बेटी", "aapki beti"),
    "self": ("you", "आप", "aap"),
    "annual": ("annual", "सालाना", "saalana"),
    "monthly": ("monthly", "मासिक", "mahine ki"),
    "weekly": ("weekly", "साप्ताहिक", "hafte ki"),
    "daily": ("daily", "दैनिक", "roz ki"),
    "family": ("family", "परिवार की", "family ki"),
    "personal": ("personal", "व्यक्तिगत", "personal"),
}


def rupees(value):
    whole, dot, fraction = format(Decimal(str(value)), "f").partition(".")
    fraction = fraction.rstrip("0")
    dot = dot if fraction else ""
    groups = [whole[-3:]]
    whole = whole[:-3]
    while whole:
        groups.insert(0, whole[-2:])
        whole = whole[:-2]
    return "₹" + ",".join(groups) + dot + fraction


def summary(t):
    facts = t.collected_facts
    parts = []
    fields = []
    if t.support_requested:
        parts.append(local(t,"You need help with education expenses.", "आपको पढ़ाई के खर्च में मदद चाहिए।",
                           "Aapko padhai ke kharch ke liye madad chahiye."))
        fields.append("support_requested")
    # Compose only complete, unambiguous groups. Other volunteered values are listed below.
    known=facts.keys()-t.conflicting_facts.keys()-t.uncertain_facts
    if {"beneficiary","education_level"} <= known and facts["beneficiary"] in {"son","daughter"}:
        person=local(t,*VALUES[facts["beneficiary"]])
        grade=facts["education_level"]
        parts.append(local(t, f"{person.capitalize()} is in {grade}.",
                           f"{person} अभी {grade.replace('Class ', 'कक्षा ')} में है।",
                           f"{person.capitalize()} abhi {grade} mein hai."))
        fields.extend(["beneficiary","education_level"])
    if {"previous_exam_level","marks_percentage"} <= known:
        exam=facts["previous_exam_level"]
        marks=facts["marks_percentage"]
        parts.append(local(t, f"The {exam} result was {marks:g}%.",
                           f"{exam.replace('Class ', 'कक्षा ')} में {marks:g}% अंक मिले।",
                           f"{exam} mein {marks:g}% marks mile."))
        fields.extend(["previous_exam_level","marks_percentage"])
    if ({"income_amount","income_period","income_owner"} <= known
            and facts["income_owner"] in {"family","personal"} and not facts.get("income_approximate")):
        amount=rupees(facts["income_amount"])
        period=local(t,*VALUES[facts["income_period"]])
        owner=local(t,*VALUES[facts["income_owner"]])
        parts.append(local(t, f"Your {period} {owner} income is {amount}.",
                           f"आपकी {owner} {period} आय {amount} है।" if facts["income_owner"]=="personal"
                           else f"आपके परिवार की {period} आय {amount} है।",
                           f"{owner.capitalize()} {period} income {amount} hai."))
        fields.extend(["income_amount","income_period","income_owner"])
    for key in ("beneficiary","education_level","previous_exam_level","marks_percentage",
                "income_amount","income_period","income_owner",*LABELS):
        if key in fields or key not in facts or key in t.conflicting_facts:
            continue
        raw=facts[key]
        text=local(t,*VALUES[raw]) if raw in VALUES else str(raw)
        if key=="income_amount":
            text=rupees(raw)
            if facts.get("income_approximate"):
                text=local(t,"about ","लगभग ","lagbhag ")+text
        if key=="marks_percentage":
            text=f"{raw:g}%"
        label=local(t,*LABELS[key])
        if key=="marks_percentage":
            label=local(t,"Marks","अंक","Marks")
        if key in t.uncertain_facts:
            text+=" "+local(t,"(please check)","(जाँचें)","(check karein)")
        parts.append(f"{label[:1].upper()}{label[1:]} — {text}.")
        fields.append(key)
    return " ".join(parts), fields


def prompt(t,key,prefix=""):
    question=local(t,*PROMPTS[key])
    ask(t,key,question)
    t.assistant_response=(prefix+" "+question).strip()
    if key=="details":
        t.confirmation_fields=[f for f in summary(t)[1] if f not in t.uncertain_facts]


def review(t,limit=False):
    text,fields=summary(t)
    from backend.knowledge.public_scholarships import available
    if limit and available():
        text += " " + local(t, "Ask about scholarships to check the public catalog.",
            "सार्वजनिक सूची देखने के लिए छात्रवृत्ति के बारे में पूछें।",
            "Public catalog dekhne ke liye scholarship ke baare mein poochhein.")
    elif limit:
        text+=" "+local(t,"Verified scheme information is unavailable. I can prepare a summary, but cannot assess eligibility.",
            "सत्यापित योजना की जानकारी उपलब्ध नहीं है। मैं सारांश बना सकता हूँ पर पात्रता नहीं बता सकता।",
            "Verified scheme ki jaankari abhi nahi hai. Main summary bana sakta hoon, eligibility nahi bata sakta.")
    key="details" if set(fields)-t.confirmed_facts-t.uncertain_facts-{"support_requested"} else "actions"
    prompt(t,key,text)
    t.response_type="knowledge_unavailable" if limit else "follow_up_question"


def handle(t):
    if t.development or t.selected_service_id or t.knowledge_pack_id:
        return
    key=t.pending_field
    text=t.current_message.casefold().strip(" .!?।")
    if t.conflicting_facts:
        return
    if key in {"income_amount","marks_percentage","education_level"} and t.confirmation_fields and text in EDIT:
        prompt(t,key)
    elif text in REVIEW and (t.support_requested or (t.collected_facts and text in {"prepare summary","prepare my summary","review details"})):
        review(t)
    elif key in MENU and text in EDIT | NO:
        prompt(t,"edit_details")
    elif key in MENU and text in SKIP | {"continue conversation"}:
        prompt(t,"actions")
    elif key=="edit_details" and text=="update school status":
        ask(t,"student_status",status_question(t))
    elif key=="edit_details" and text in YES:
        prompt(t,"edit_details")
    elif key in MENU and text in {"change income","correct marks","update education","change beneficiary","change income owner","change income period"}:
        field={"change income":"income_amount","correct marks":"marks_percentage",
               "update education":"education_level","change beneficiary":"beneficiary",
               "change income owner":"income_owner","change income period":"income_period"}[text]
        prompt(t,field)
    elif key=="details" and text in YES:
        t.confirmed_facts.update(t.confirmation_fields)
        prompt(t,"actions",local(t,"Details confirmed.","विवरण की पुष्टि हो गई।","Details confirm ho gayi hain."))
    elif key=="income_period" and not t.confirmation_fields and text in {"annual","monthly","weekly","daily"}:
        t.correction=True
        t.incoming[key]=text
        t.operation="period"
        t.pending_field=t.pending_question=""
        return "merge"
    elif key=="income_owner" and not t.confirmation_fields and text in {"family","personal"}:
        t.correction=True
        t.incoming[key]=text
        t.operation="owner"
        t.pending_field=t.pending_question=""
        return "merge"
    elif key in MENU and sounds_enrolled(text) and len(text)<60 and not any(c.isdigit() for c in text):
        # No enrollment question was asked. Do not treat a garbled answer as confirmation.
        prompt(t,"actions",local(t,"I couldn't verify that. Please rephrase or edit the details.",
            "समझ नहीं आया। दोबारा बताएं या विवरण सुधारें।","Samajh nahi aaya. Phir se boliye ya details badlein."))
        t.clarification_required=True
        t.response_type="clarification"
    else:
        return
    t.processing_route="contextual"
    return "finalize"
