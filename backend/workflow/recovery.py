"""Short answers only. A noisy token may propose a question, never a fact."""
import re
from difflib import SequenceMatcher

from .context import YES, NO, SKIP
from .questions import ask, local

STATUS = {"student_status", "status_candidate"}
UNCERTAIN = SKIP | {"i am not sure","i'm not sure","shayad","शायद","i don't know yet","not certain"}
RECEIPT = {"mil gaya","ban gaya","मिल गया","बन गया","received","got it","yes i have it"}
APPLIED = {"apply kiya hai","applied for it","applied for","pending hai","आवेदन किया है"}
NEGATIVE = {"abhi nahi","nahi hai","abhi nahi hai","not yet","नहीं है","अभी नहीं"}
NEGATION = re.compile(r"\b(?:not|never|no|nahin?|mat|without|isn't|hasn't|wasn't|didn't)\b|नहीं|नही", re.I)


def status_question(t):
    person = t.collected_facts.get("beneficiary")
    if person == "son":
        return local(t,"Is your son studying in school now?", "क्या आपका बेटा अभी स्कूल में पढ़ रहा है?",
                     "Kya aapka beta abhi school mein padh raha hai?")
    if person == "daughter":
        return local(t,"Is your daughter studying in school now?", "क्या आपकी बेटी अभी स्कूल में पढ़ रही है?",
                     "Kya aapki beti abhi school mein padh rahi hai?")
    return local(t,"Is the student attending school now?", "क्या विद्यार्थी अभी स्कूल में पढ़ रहा है?",
                 "Kya student abhi school mein padh raha hai?")


def sounds_enrolled(text):
    # Compare only bounded status tokens, allowing common inserted vowels.
    if not re.fullmatch(r"(?:(?:st[ou]+d[ae]nt|isudent|he|she|woh|student|is|already|olaredi|alredi|alrady) ){0,4}"
                        r"en[a-z]{3,9}(?: hai| hain)?", text):
        return False
    token = next(w for w in text.split() if w.startswith("en"))
    consonants = re.sub(r"[aeiou]|(.)\1", r"\1", token)
    return (consonants in {"nrld","nrl"} and
            SequenceMatcher(None,token,"enrolled").ratio() >= .66)


def classify_status(text):
    """Return a contextual interpretation for an active school attendance question."""
    if "?" in text or len(text)>95 or re.match(r"^(?:is he|is she|is the|kya|क्या) ",text):
        return None
    if text in UNCERTAIN:
        return "unknown"
    if text in YES:
        return "enrolled"
    if text in NO | NEGATIVE:
        return "not_enrolled"
    body = re.sub(r"^(?:(?:student|he|she|woh|voh|vah|mera beta|meri beti|वह|मेरा बेटा|मेरी बेटी|उसका|uska|वो|is|has|already|abhi|अभी) )+", "", text)
    if re.fullmatch(r"(?:not enrolled(?: yet)?|admission nahin? hua(?: hai)?|दाखिला नहीं हुआ(?: है)?|नामांकित नहीं है)",body):
        return "not_enrolled"
    if NEGATION.search(text):
        return None
    body = re.sub(r"\bskool\b","school",body)
    body = re.sub(r"\bedamishan\b","admission",body)
    body = re.sub(r"\blenaa\b","lena",body)
    body = re.sub(r"\bjaataa\b","jaata",body)
    if re.fullmatch(r"dropped out(?: last year)?|school chhod diya(?: hai)?|स्कूल छोड़ दिया है",body):
        return "previous"
    if re.fullmatch(r"(?:admission pending(?: hai)?|waiting for admission|दाखिला अभी बाकी है)",body):
        return "pending"
    if re.fullmatch(r"applying(?: for admission)?|admission (?:lena hai|ke liye apply kar rah[ai] hai)|"
                    r"दाखिला लेना है|आवेदन कर रह[ाी] है",body):
        return "applying"
    if re.fullmatch(r"enrolled(?: hai)?|(?:currently )?(?:studying|attending school)|taken admission|"
                    r"admission ho (?:gaya|chuka) hai|pehle se admission hai|दाखिला हो गया है|नामांकित है|"
                    r"(?:pehle se )?(?:school (?:mein )?)?(?:padht[ai]|padh rah[ai]|jaa?t[ai]) hai|"
                    r"(?:स्कूल (?:में )?)?(?:पढ़त[ाी]|पढ़ रह[ाी]|जात[ाी]) है",body):
        return "enrolled"
    if text == "already" or body in {"already","admission","enrolment","enrol","एनरोल है","स्टूडेंट एनरोल्ड है"} or sounds_enrolled(text):
        return "propose"
    return None


def clarify_status(t, candidate=False):
    if candidate:
        prompt=local(t,"Did you mean the student is already enrolled?",
                     "क्या आपका मतलब है कि दाखिला हो चुका है?",
                     "Kya aapka matlab hai ki admission pehle hi ho chuka hai?")
    elif t.question_attempts:
        prompt=local(t,"Choose the current school status below, or select Not sure to continue.",
                     "नीचे सही विकल्प चुनें। पता न हो तो ‘पता नहीं’ चुनें।",
                     "Koi baat nahi. Neeche sahi option chunein, ya ‘Pata nahi’ se aage badhein.")
    else:
        prompt=local(t,"I didn't catch that. Choose the current school status or type your answer.",
                     "समझ नहीं आया। स्कूल की स्थिति चुनें या लिखें।",
                     "Samajh nahi aaya. School ka status chunein ya likhein.")
    ask(t,"status_candidate" if candidate else "student_status",prompt,"status_review")
    t.operation="status_review"
    t.processing_route="contextual"
    return "finalize"


def handle(t):
    key=t.pending_field
    text=t.current_message.casefold().strip(" \n\t.!।")
    if key=="beneficiary" and not t.conflicting_facts.get(key) and text in {"someone else","koi aur","कोई और"}:
        ask(t, key, local(t, "How are you related to the student? Please leave out names.",
                          "विद्यार्थी से आपका क्या रिश्ता है? नाम न बताएं।",
                          "Student se aapka kya rishta hai? Naam na batayein."), "relationship")
        return "finalize"
    if not t.interactive and (t.development or t.selected_service_id or key not in STATUS):
        return
    if key in {"income_amount","marks_percentage"} and t.confirmation_fields and text in {"maybe","shayad","शायद"}:
        t.assistant_response = local(t,"Please check the number, or choose Not sure.",
                                    "अंक जाँचें या ‘पता नहीं’ चुनें।","Number check karein ya ‘Pata nahi’ chunein.")
        t.response_type="clarification"
        t.clarification_required=True
        return "finalize"
    if key=="proof_candidate":
        if text in YES:
            ask(t,"document:income certificate",local(t,"Do you have the income certificate?",
                "क्या आपके पास आय प्रमाण पत्र है?","Kya aapke paas income certificate hai?"))
            return "finalize"
        if text in NO | UNCERTAIN | {"another document"}:
            ask(t,"proof_name",local(t,"Which document do you mean?", "कौन सा दस्तावेज़?",
                "Kaun sa document hai?"))
            return "finalize"
    if re.fullmatch(r"(?:mere paas |मेरे पास )?(?:haaee pramaa?n patra|हाई प्रमाण पत्र)(?: nahin? hain?| नहीं है| hai| है)?",text):
        ask(t,"proof_candidate",local(t,"Do you mean the income certificate?",
            "क्या आप आय प्रमाण पत्र की बात कर रहे हैं?","Kya aap income certificate ki baat kar rahe hain?"),
            "proof_identity")
        return "finalize"
    if key in STATUS and re.fullmatch(r"(?:abhi )?class (?:[1-9]|1[0-2]) mein padh rah[ai] hai",text):
        grade="Class "+re.search(r"\d+",text)[0]
        if grade==t.collected_facts.get("education_level"):
            text="padh raha hai"
    if key not in STATUS and "student_status" not in t.deferred_fields:
        return
    if t.confirmation_fields or t.conflicting_facts:
        return
    active=key in STATUS
    if key=="status_candidate" and text in NO | NEGATIVE:
        return clarify_status(t)
    if not active and text in YES | NO | NEGATIVE | UNCERTAIN:
        return
    if re.search(r"\b(?:my |mer[ai] |she\b|he\b)|मेर[ाी] ",text):
        current=t.collected_facts.get("beneficiary")
        if (current=="son" and re.search(r"\bshe\b|beti|daughter|बेटी",text)
                or current=="daughter" and re.search(r"\bhe\b|beta|son|बेटा",text)):
            return
    value=classify_status(text)
    if value=="propose":
        return clarify_status(t,True) if active else None
    if value=="unknown":
        t.deferred_fields.add("student_status")
        t.uncertain_facts.add("student_status")
        t.operation="defer"
    elif value in {"previous","pending"}:
        # No such official category exists in the demo pack.
        t.incoming["admission_context"]=value
        t.deferred_fields.add("student_status")
        t.operation="status"
    elif value:
        t.incoming["student_status"]=value
        t.operation="status"
    elif active and re.search(r"\b(?:enarold|enrold|enrolled|enrolment|enrollment|stoodent|inad)\b|एनरोल",text) and not re.search(
            r"\d|₹|%|income|marks|certificate|actually|correction|my |meri |mera |पढ़ाई",text):
        return clarify_status(t)
    else:
        return
    t.current_intent="provide_information"
    t.processing_route="contextual"
    t.pending_field=t.pending_question=""
    return "merge"
