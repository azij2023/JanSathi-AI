"""Local intent routing and source-backed preparation for the public catalog."""
import re

from backend import config
from backend.intelligence.intent_rules import is_official_approval_request
from backend.knowledge import public_scholarships as catalog
from backend.intelligence.normalization import has_correction_cue
from backend.policy.schemas import Truth
from .questions import ask, local
from . import preparation, public_context as context

INTENTS = {
    "help": r"helpdesk|human (help|support)|सहायता केंद्र|speak with a person|insaan se baat|इंसान से बात|मानव सहायता",
    "deadline": r"deadline|last date|closing date|applications open|अंतिम तारीख|आखिरी (?:तारीख|तिथि)|आवेदन.*खुले",
    "document_alternative": r"(certificate|प्रमाण पत्र).*(substitute|replace|alternative|jagah|विकल्प)|substitute.*certificate",
    "missing": r"(?:income certificate|aay pramaan patra|आय प्रमाण पत्र).*(?:nahi|nahin|नहीं|missing)|(?:don't|do not).*(?:income certificate)",
    "expired": r"(?:income certificate|आय प्रमाण पत्र).*(?:expired|समाप्त)",
    "available": r"(?:income certificate|आय प्रमाण पत्र).*(?:available|mil gaya|मिल गया)|i have (?:an? |the )?income certificate",
    "apply": r"where.*apply|how.*apply|apply.*(?:kahan|kaise)|(?:kahan|kaise).*apply|form bhar|official (?:link|portal)|आवेदन.*(?:कहाँ|कहां|कैसे)|(?:कहाँ|कैसे).*आवेदन",
    "benefit": r"how much.*(?:pay|get)|kitna mil|कितनी राशि|scholarship amount",
    "requirements": r"marks.*(?:kam|required|requirement)|eligibility conditions|कितने अंक|कितने प्रतिशत",
    "documents": r"\b(?:documents|checklist)\b|दस्तावेज़|दस्तावेज|kagaz",
    "alternatives": r"other options?|alternative (?:scheme|scholarship)|aur koi option|doosri scholarship|दूसरी छात्रवृत्ति|दूसरा विकल्प",
    "discover": r"scholarship|student aid|छात्रवृत्ति|chhatravritti|kuch paisa mil",
}


def interpret(text, active=False):
    text = text.casefold().strip()
    for intent, pattern in INTENTS.items():
        if re.search(pattern, text) and (active or intent == "discover"
                                        or re.search(r"scholarship|छात्रवृत्ति", text)):
            return intent
    return None


def portal_text(state, pack):
    return local(state,
        f"The reviewed rules cover {pack.academic_year}. The current application window is unverified.",
        f"समीक्षित नियम {pack.academic_year} के हैं। वर्तमान आवेदन अवधि की पुष्टि नहीं है।",
        f"Reviewed rules {pack.academic_year} ke hain. Abhi application window verified nahi hai.")


QUESTIONS = [
    ("public_domicile", "west_bengal", "Is the student domiciled in West Bengal?", "क्या विद्यार्थी पश्चिम बंगाल का मूल निवासी है?", "Kya student ka domicile West Bengal hai?"),
    ("public_year", "2025-26", "Which academic year?", "कौन सा शैक्षणिक वर्ष?", "Kaunsa academic year?"),
    ("public_board", "listed", "Which Class 10 board?", "कक्षा 10 का कौन सा बोर्ड?", "Class 10 ka kaunsa board?"),
    ("public_route", "fresh", "Fresh application or renewal?", "नया आवेदन या नवीनीकरण?", "Fresh application ya renewal?"),
    ("public_institution", "wb", "Is the school in West Bengal?", "क्या स्कूल पश्चिम बंगाल में है?", "School West Bengal mein hai?"),
]


def question(t):
    if t.public_switch:
        return "public_person", local(t, "Another student needs a separate case. Continue this student’s case?",
            "दूसरे विद्यार्थी के लिए नया केस शुरू करें। इसी विद्यार्थी के साथ जारी रखें?",
            "Doosre student ke liye naya case shuru karein. Isi student ke saath continue karein?")
    if t.public_document:
        return "public_document", local(t, "Which status is correct?", "कौन सी स्थिति सही है?", "Kaunsa status sahi hai?")
    if t.public_route == "renewal" or t.public_exception:
        return "", ""
    for key, supported, *labels in QUESTIONS:
        if getattr(t, key):
            if getattr(t, key) != supported:
                break
        elif key not in t.deferred_fields:
            return key, local(t, *labels)
    return "", ""


def comparison(t, pack):
    rows = []
    for key, value, _, threshold, truth in catalog.requirements(t, pack):
        if key == "marks":
            supplied = "—" if value is None else f"{value:g}%"
            rule = local(t, "Class 10 marks at least", "कक्षा 10 में कम से कम", "Class 10 marks kam se kam")
            criterion = f"{threshold}%"
        else:
            supplied = "—" if value is None else preparation.rupees(value)
            rule = local(t, "Annual family income at most", "परिवार की अधिकतम वार्षिक आय",
                         "Saalana family income zyada se zyada")
            criterion = preparation.rupees(threshold)
        status = {
            Truth.TRUE: local(t, "appears met", "पूरी होती दिखती है", "condition poori lagti hai"),
            Truth.FALSE: local(t, "outside standard criterion", "सामान्य शर्त से बाहर", "standard condition se bahar"),
            Truth.UNKNOWN: local(t, "information missing or uncertain", "जानकारी अधूरी या अनिश्चित", "jaankari adhuri ya uncertain hai"),
        }[truth]
        rows.append(f"{rule} {criterion} · {supplied} · {status}")
    return rows


DOCUMENTS = {
    "marksheet": (r"marksheets?|mark sheets?|अंकपत्र|अंकतालिका", "Class 10 marksheet · both sides", "कक्षा 10 की अंकतालिका · दोनों ओर", "Class 10 marksheet · dono taraf"),
    "admission receipt": (r"(?:admission|enrolment|dakhil[ae]) (?:ki )?(?:receipt|rasid|raseed)|(?:दाखिले|प्रवेश) की रसीद", "Admission receipt", "प्रवेश की रसीद", "Admission receipt"),
    "income certificate": (r"(?:family )?(?:income|aa[ey]|aay|aai|आय)(?: ka)?\s*(?:certificate|pram+a+n patra?|प्रमाण\s*पत्र)", "Family income certificate", "परिवार का आय प्रमाण पत्र", "Family income certificate"),
    "residence certificate": (r"domicile (?:certificate|proof)|निवास प्रमाण", "Domicile proof", "निवास प्रमाण", "Domicile proof"),
    "bank passbook": (r"passbook|पासबुक", "Passbook first page · official portal only", "पासबुक का पहला पृष्ठ · केवल पोर्टल पर", "Passbook first page · sirf portal par"),
    "last exam record": (r"last exam record", "Last examination marksheet · both sides", "अंतिम परीक्षा की अंकतालिका · दोनों ओर", "Last exam marksheet · dono taraf"),
    "gap declaration": (r"gap declaration", "School head declaration if qualifying year differs from {year}", "परीक्षा वर्ष {year} से अलग होने पर प्रधानाचार्य का पत्र", "Exam year {year} se alag ho to school head ka letter"),
}
STATUS = {
    "available": ("reported available", "उपलब्ध बताया", "available bataya"),
    "missing": ("missing", "नहीं है", "nahi hai"),
    "pending": ("pending", "लंबित", "pending"),
    "expired": ("expired", "अवधि समाप्त", "expired"),
    "unknown": ("unknown", "अज्ञात", "pata nahi"),
    "conflict": ("conflicting reports", "परस्पर विरोधी जानकारी", "alag reports"),
}


VALIDITY = {
    "future": ("future expiry", "आगे समाप्ति", "baad mein expire"),
    "expired": ("past expiry", "अवधि समाप्त", "expire ho gaya"),
    "today": ("expires today", "आज समाप्ति", "aaj expiry"),
    "valid": ("valid", "वैध", "valid"),
    "not_expired": ("not expired", "अभी समाप्त नहीं", "expire nahi hua"),
}


def checklist(t, pack):
    items = []
    for key, (_, *labels) in DOCUMENTS.items():
        label = local(t, *labels).format(year=pack.academic_year[:4])
        conflict = t.document_conflicts.get(key)
        status = t.document_statuses.get(key, "unknown")
        description = local(t, *STATUS["conflict" if conflict else status])
        validity = t.public_validity.get(key, "")
        if validity and not conflict:
            description += " · " + local(t, "self-reported", "स्वयं बताया", "khud bataya") + " " + local(t, *VALIDITY[validity])
        items.append(catalog.Item(document_id=key, validity=validity, label=label, citizen_reported_status=status,
                                  conflicting_status=conflict, conditional=key == "gap declaration",
                                  display=f"{label} · {description}"))
    return items


def guidance(t, pack):
    """One projection for reviewed chat, consented resume, speech, report and print."""
    if (not pack or not catalog.enabled() or t.knowledge_mode != "public" or not t.public_discovery
            or t.public_switch or not catalog.compatible(t)):
        return None
    historical = (t.public_year == pack.academic_year and t.public_domicile == "west_bengal"
                  and t.public_route != "renewal" and t.public_institution != "other"
                  and not t.public_exception and t.public_board == "listed"
                  and not t.conflicting_facts and t.collected_facts.get("education_level") in ("Class 11", "Class 12"))
    checks, missing, conditions = [], [], []
    for key, value, en, hi, mix in QUESTIONS:
        if not getattr(t, key) and (key in ("public_year", "public_domicile") or historical
                or (key == "public_board" and t.public_year == pack.academic_year and t.public_route != "renewal")):
            missing.append(key)
            checks.append(local(t, en, hi, mix))
    if not t.collected_facts.get("education_level"):
        missing.append("education_level")
        checks.append(local(t, "Verify regular Class XI or XII study.", "नियमित कक्षा 11 या 12 की पुष्टि करें।",
                            "Regular Class 11 ya 12 verify karein."))
    if historical:
        rows = comparison(t, pack)
        for row, (key, value, op, threshold, result) in zip(rows, catalog.requirements(t, pack)):
            conditions.append(catalog.Condition(field=key, value=value, operator=op, threshold=threshold,
                                                result=result, display=row))
            if value is None:
                missing.append(key)
        checks.append(local(t, "Fresh route reference only. Ask the school about attendance, gaps, concurrent awards and board topper exceptions.",
            "केवल नए आवेदन का संदर्भ। नियमित पढ़ाई, अंतराल, अन्य छात्रवृत्ति और बोर्ड टॉपर अपवाद स्कूल से जाँचें।",
            "Sirf fresh route ka reference. School se regular study, gap, doosri scholarship aur board topper exception check karein."))
    else:
        checks.append(reason(t, pack))
    items = checklist(t, pack) if historical else []
    unresolved = [i for i in items if i.conflicting_status or i.citizen_reported_status in {"missing", "expired", "pending"}]
    action = local(t, "Ask the school or SVMCM helpdesk to confirm the cycle and application route.",
                   "स्कूल या SVMCM सहायता केंद्र से वर्ष और आवेदन के प्रकार की पुष्टि करें।",
                   "School ya SVMCM helpdesk se year aur application route confirm karein.")
    if unresolved:
        action = " · ".join(i.display for i in unresolved) + ". " + local(t,
            "Ask the school which proof to prepare. Confirm the window with the helpdesk.",
            "स्कूल से प्रमाण और सहायता केंद्र से आवेदन अवधि पूछें।",
            "School se proof aur helpdesk se application window check karein.")
    status = portal_text(t, pack)
    if historical:
        close = pack.closing_date
        if close:
            day = close.strftime("%d %b %Y")
            status += " " + local(t, f"Historical fresh student deadline {day}. Institution deadline unknown.",
                f"नए छात्र आवेदन की पुरानी अंतिम तिथि {day}। संस्थान की तिथि अज्ञात है।",
                f"Purani fresh student deadline {day}. Institution ki date maloom nahi.")
        else:
            status += " " + local(t, "Fresh student closing date and institution deadline unconfirmed.",
                "नए आवेदन और संस्थान की अंतिम तिथियों की पुष्टि नहीं है।",
                "Fresh student aur institution ki last dates confirm nahi hain.")
    changed = t.public_review or t.public_version != pack.version
    if changed:
        checks.insert(0, local(t, "Catalog changed. Recheck these details.", "सूची बदली है। फिर जाँचें।", "Catalog badla hai. Phir check karein."))
    links = ["portal", "help", "national_referral"]
    if historical:
        links += ["guidelines", "application", "faq"]
    summaries = [c.display for c in conditions]
    if (not summaries and not t.collected_facts.get("education_level") and t.public_year == pack.academic_year
            and t.public_domicile == "west_bengal" and not t.public_route and not t.public_exception):
        summaries = [checks[0]]
    observations = [i.display for i in items if i not in unresolved and (i.validity or i.citizen_reported_status == "available")]
    spoken = " ".join([status, *observations, *(c.display + "." for c in conditions), action])
    return catalog.Guidance(scheme=pack.scheme, authority=pack.authority, reviewed_on=pack.retrieved_on,
        year=pack.academic_year, requested_year=t.public_year, route=t.public_route or "unknown",
        version=pack.version, window=pack.status, historical_student_close=pack.closing_date if historical else None,
        institution_deadline=None, jurisdiction=t.public_domicile, institution=t.public_institution, board=t.public_board,
        applicable=historical, conditions=conditions, items=items, missing_fields=missing, source_changed=changed,
        status=status, checks=checks, comparisons=summaries, documents=[i.display for i in items],
        next_action=action, spoken=spoken, links={k:pack.sources[k] for k in links},
        sections={k:pack.sections[k] for k in links})


def reason(t, pack):
    if t.public_route == "renewal":
        return local(t, "Renewal needs separate verification.", "नवीनीकरण की अलग जाँच चाहिए।", "Renewal alag verify karna hoga.")
    if t.public_year and t.public_year != pack.academic_year:
        return local(t, "Your academic year is outside the reviewed cycle.", "आपका वर्ष समीक्षित सत्र से अलग है।", "Aapka year reviewed cycle se alag hai.")
    if t.public_exception or t.public_board == "other" or t.public_institution == "other":
        return local(t, "Board, institution or exception requires official review.", "बोर्ड, संस्थान या अपवाद की आधिकारिक जाँच ज़रूरी है।", "Board, school ya exception official review maangta hai.")
    return local(t, "Confirm the student profile before comparing.", "तुलना से पहले विद्यार्थी का विवरण जाँचें।", "Comparison se pehle student details check karein.")


def respond(t, pack, intent):
    card = guidance(t, pack)
    if not card:
        text = local(t,
            "This catalog covers West Bengal higher-secondary SVMCM. Ask your school or check scholarships.gov.in for other possibilities.",
            "इस सूची में पश्चिम बंगाल की उच्च माध्यमिक SVMCM योजना है। दूसरे विकल्पों के लिए स्कूल या scholarships.gov.in से पूछें।",
            "Is catalog mein West Bengal higher-secondary SVMCM hai. Doosre options ke liye school ya scholarships.gov.in check karein.")
    elif not card.applicable and intent not in {"alternatives", "help"}:
        text = pack.scheme + " · " + card.status + " " + reason(t, pack) + " " + card.next_action
    elif intent == "discover" and t.public_board:
        text = pack.scheme + " · " + card.status + " " + card.next_action
    elif intent == "deadline":
        text = card.status
    elif intent == "apply":
        text = card.status + " " + local(t,
            "The reviewed route used portal registration, form entry, document upload and review before submission. Check current instructions first.",
            "समीक्षित प्रक्रिया में पोर्टल पर पंजीकरण, फ़ॉर्म, दस्तावेज़ और जमा करने से पहले जाँच थी। पहले वर्तमान निर्देश पूछें।",
            "Reviewed process mein portal registration, form, documents aur submit se pehle review tha. Pehle current instructions check karein.")
    elif intent == "help":
        text = local(t, "Use the official helpdesk below or contact your school office.",
                     "नीचे दिए गए आधिकारिक सहायता केंद्र या अपने स्कूल से संपर्क करें।",
                     "Neeche official helpdesk ya school office se baat karein.")
    elif intent == "observation":
        text = card.next_action
    elif intent == "document_alternative":
        text = local(t, "The published fresh route lists a family income certificate. No substitute was verified. See the portal's certificate format and ask the school or helpdesk about the issuing authority.",
                     "नए आवेदन की सूची में परिवार का आय प्रमाण पत्र है। किसी विकल्प की पुष्टि नहीं है। पोर्टल का प्रारूप देखें और स्कूल या सहायता केंद्र से जारी करने वाले अधिकारी के बारे में पूछें।",
                     "Fresh route mein family income certificate hai. Koi substitute verify nahi hua. Portal ka format dekhein aur issuing authority ke liye school ya helpdesk se poochhein.")
    elif intent == "documents":
        text = (" · ".join(card.documents) or card.status)
    elif intent == "benefit":
        rate = preparation.rupees(pack.monthly_rate)
        text = local(t, f"The {pack.academic_year} higher-secondary schedule lists {rate} per month. The authority decides awards.",
                     f"{pack.academic_year} की उच्च माध्यमिक दर {rate} प्रति माह है। निर्णय संबंधित विभाग करता है।",
                     f"{pack.academic_year} ki higher-secondary rate {rate} mahine ki hai. Award authority decide karti hai.")
    elif intent == "alternatives":
        text = local(t, "This catalog has one reviewed pathway. Ask your school about alternatives or check the National Scholarship Portal.",
                     "इस सूची में एक समीक्षित योजना है। दूसरे विकल्पों के लिए स्कूल या राष्ट्रीय छात्रवृत्ति पोर्टल देखें।",
                     "Catalog mein ek reviewed pathway hai. Doosre options ke liye school ya National Scholarship Portal dekhein.")
    else:
        text = pack.scheme + " · " + card.status
        if card.comparisons:
            text += " " + ". ".join(card.comparisons) + "."
    key, prompt = question(t) if card else ("", "")
    if t.public_year and t.public_year != pack.academic_year and card and intent in {"alternatives", "help"}:
        text += " " + local(t, "For your year, confirm the rules directly with the school or helpdesk.",
            "अपने वर्ष के नियम स्कूल या सहायता केंद्र से पूछें।", "Apne year ke rules school ya helpdesk se confirm karein.")
    t.confirmation_fields = []
    if prompt:
        ask(t, key, prompt)
    else:
        t.pending_field = t.pending_question = ""
    t.current_intent = "public_" + intent
    t.processing_route = "contextual"
    t.response_type = "public_scholarship"
    t.assistant_response = (text + " " + prompt).strip()
    return "finalize"


def stop(t, text, kind="clarification"):
    t.assistant_response = text
    t.processing_route = "contextual"
    t.response_type = kind
    t.clarification_required = kind == "clarification"
    return "finalize"


def document_reply(t, text, pack):
    resolving = t.public_document and text in STATUS and text != "conflict"
    entries = [(t.public_document, text)] if resolving else context.clauses(text + ("?" if t.current_message.strip().endswith("?") else ""), DOCUMENTS)
    if not entries:
        if re.search(r"certificate|प्रमाण\s*पत्र|pramaan patra", text):
            return stop(t, local(t, "Which certificate?", "कौन सा प्रमाण पत्र?", "Kaunsa certificate?"))
        return None
    uncertain = []
    for key, clause in entries:
        status, validity = (text, "") if resolving else context.observation(clause)
        old = t.document_statuses.get(key, "unknown")
        if status is None:
            uncertain.append(key)
            if validity == "not_expired" and old != "expired":
                t.public_validity[key] = validity
            continue
        if status == "unknown" and not resolving:
            status = old if old != "expired" else "unknown"
        if old not in {"unknown", status} and not resolving and not re.search(
                r"\bnow\b|received|got |mil gay|मिल ग|अब|ab |expired|no longer|lost|actually|correction|खो ग", clause):
            t.document_conflicts[key] = status
            uncertain.append(key)
            continue
        t.document_statuses[key] = status
        t.document_conflicts.pop(key, None)
        if validity:
            t.public_validity[key] = validity
        elif resolving or old != status:
            t.public_validity.pop(key, None)
        t.changed.add("document_statuses")
    t.public_document = next(iter(uncertain or t.document_conflicts), "")
    if t.public_document:
        label = local(t, *DOCUMENTS[t.public_document][1:]).format(year=pack.academic_year[:4])
        ask(t, "public_document", label + " · " + question(t)[1])
        return stop(t, t.pending_question)
    result = respond(t, pack, "observation")
    if (card := guidance(t, pack)) and card.applicable:
        details = [i.display for i in card.items if i.document_id in dict(entries)
                   and i.display not in t.assistant_response]
        t.assistant_response = " ".join([*details, t.assistant_response])
    return result


def handle(t):
    if t.development or t.selected_service_id or t.knowledge_pack_id:
        return None
    text = t.current_message.casefold().strip(" .!?।").replace("’", "'")
    text = re.sub(r"\b(is|was|has|have|did|does|do)n[\x27]t\b", r"\1 not", text)
    active = t.public_discovery or t.support_requested
    intent = interpret(text, active)
    if catalog.enabled() and (active or t.collected_facts.get("beneficiary")):
        if t.public_switch or context.beneficiary_change(text, t.collected_facts.get("beneficiary")):
            if t.public_switch and text in {"continue current student", "same student", "yes", "haan", "हाँ"}:
                t.public_switch = False
                if pack := catalog.available():
                    return respond(t, pack, "discover")
            t.public_switch = True
            ask(t, *question(t))
            return stop(t, t.pending_question)
    if (active or intent == "discover") and (context.authority(text) or is_official_approval_request(text)):
        return stop(t, local(t, "I cannot guarantee an award. The authority decides. Ask the school to verify the requirements.",
            "मैं छात्रवृत्ति की गारंटी नहीं दे सकता। निर्णय विभाग करता है। स्कूल से शर्तें जाँचें।",
            "Scholarship ki guarantee nahi de sakta. Faisla authority karti hai. School se conditions verify karein."), "authority_boundary")
    if t.public_discovery:
        if context.incidental(text, t.collected_facts.get("beneficiary")) and not intent:
            return stop(t, local(t, "We can continue with this student.", "इसी विद्यार्थी के साथ जारी रखें।",
                                 "Isi student ke saath continue karein.") + " " + t.pending_question)
        if re.search(r"\bst(?:oo|u)dent\b.*\b(?:ola?redi|en[ao]r?old|inad)\b", text):
            return stop(t, local(t, "Please rephrase the enrollment status or edit the transcript.",
                "नामांकन की स्थिति फिर से बताएं या पाठ सुधारें।", "Enrollment status dobara batayein ya transcript edit karein."))
    if t.conflicting_facts:
        return None
    # The preparation and extraction paths own volunteered multi-fact requests.
    fact_statement = re.search(r"\b(?:income is|marks were|scored|saalana aay|percent)\b|आय है|अंक मिले", text)
    if len(text) > 125 or (re.search(r"\d", text) and (fact_statement or has_correction_cue(text))):
        intent = None
    if not catalog.enabled() or not t.public_discovery:
        if re.search(r"certificate|प्रमाण\s*पत्र|pramaan patra", text) and re.search(
                r"not (?:yet )?(?:available|expired|received)|unavailable|उपलब्ध नहीं|के पास नहीं|मेरे पास नहीं|expired? nahi|समाप्त नहीं", text):
            return stop(t, local(t, "Please confirm the document status. I can record it for preparation.",
                "दस्तावेज़ की स्थिति स्पष्ट करें। इसे तैयारी के लिए दर्ज कर सकते हैं।",
                "Document status confirm karein. Preparation ke liye note kar sakte hain."))
    if not catalog.enabled():
        if text == "details sahi hain" and t.pending_field == "details":
            t.confirmed_facts.update(t.confirmation_fields)
            preparation.prompt(t, "actions", local(t, "Details confirmed.", "विवरण की पुष्टि हुई।", "Details confirm ho gayi hain."))
            return "finalize"
        if intent == "discover" and not config.KNOWLEDGE_PACK_PATH and (active or re.search(r"liye|koee|koi|उसके|for him|for her", text)):
            t.assistant_response = local(t,
                "You are asking about a scholarship. No authorized scholarship catalog is configured for this mode.",
                "आप छात्रवृत्ति के बारे में पूछ रहे हैं। इस मोड में अधिकृत सूची उपलब्ध नहीं है।",
                "Aap scholarship ke baare mein pooch rahe hain. Is mode mein authorized catalog available nahi hai.")
            t.response_type = "knowledge_unavailable"
            return "finalize"
        return None
    pack = catalog.available()
    if not pack:
        if intent:
            t.assistant_response = local(t, "The verified public catalog is unavailable. Ask your school for guidance.",
                "सत्यापित सार्वजनिक सूची उपलब्ध नहीं है। स्कूल से मार्गदर्शन लें।",
                "Verified public catalog available nahi hai. School se guidance lein.")
            t.response_type = "knowledge_unavailable"
            return "finalize"
        return None
    if text == "details sahi hain" and t.pending_field == "details":
        t.confirmed_facts.update(t.confirmation_fields)
        preparation.prompt(t, "actions")
        t.assistant_response = local(t, "Details confirmed. Ask about scholarships to check the published options.",
            "विवरण की पुष्टि हुई। प्रकाशित विकल्प देखने के लिए छात्रवृत्ति के बारे में पूछें।",
            "Details confirm ho gayi hain. Published options ke liye scholarship ke baare mein poochhein.")
        return "finalize"
    pending = t.pending_field
    if t.public_discovery:
        if intent != "document_alternative" and (route := document_reply(t, text, pack)):
            return route
        application = context.route(text)
        if application and t.current_message.strip().endswith("?"):
            application = "ask"
        if application == "ask":
            if re.search(r"not (?:applying for )?renewal|renewal (?:nahi|नहीं)", text) and t.public_route == "renewal":
                t.public_route = ""
            ask(t, "public_route", local(t, *QUESTIONS[3][2:]))
            return stop(t, t.pending_question)
        if application:
            t.public_route = application
            intent = "requirements"
        elif re.search(r"board topper|बोर्ड टॉपर|year gap|study gap|दूसरी सरकारी छात्रवृत्ति|already receiving a scholarship", text):
            t.public_exception = True
            intent = "requirements"
        elif pending in {"public_domicile", "public_institution"} and text in {"yes", "no", "haan", "nahi", "हाँ", "नहीं"}:
            yes = text in {"yes", "haan", "हाँ"}
            setattr(t, pending, ("west_bengal" if pending == "public_domicile" else "wb") if yes else "other")
            intent = "requirements"
        elif text in {"school in west bengal", "school outside west bengal", "स्कूल पश्चिम बंगाल में है"}:
            t.public_institution = "other" if "outside" in text else "wb"
            intent = "requirements"
        elif re.fullmatch(r"(?:(?:my )?domicile (?:is |changed to )?)?(?:west bengal|पश्चिम बंगाल|paschim bangal)", text):
            t.public_domicile = "west_bengal"
            intent = "discover"
        elif (re.fullmatch(r"(?:(?:my )?domicile (?:is |changed to )?)?(?:other state|another state|bihar|बिहार|odisha|ओडिशा|assam|delhi|kerala|jharkhand|maharashtra|uttar pradesh|karnataka|punjab|rajasthan)", text)
              or re.match(r"^(?:my )?domicile (?:is |changed to )", text)):
            t.public_domicile = "other"
            intent = "discover"
        elif match := re.fullmatch(r"(?:(?:for )?(?:academic year|शैक्षणिक वर्ष) (?:is |changed to )?)?(20\d\d)[-–](\d\d)", text):
            t.public_year = f"{match[1]}-{match[2]}"
            intent = "requirements"
        elif text in {"wbbse", "west bengal board of secondary education", "west bengal madrasa board", "पश्चिम बंगाल माध्यमिक बोर्ड"}:
            t.public_board = "listed"
            intent = "requirements"
        elif text in {"cbse", "icse", "other board", "सीबीएसई"}:
            t.public_board = "other"
            intent = "requirements"
        elif re.fullmatch(r"(?:board|year|academic year) (?:unknown|not sure)|unknown (?:board|year)", text):
            key = "public_board" if "board" in text else "public_year"
            setattr(t, key, "")
            t.deferred_fields.add(key)
            intent = "requirements"
        elif pending.startswith("public_") and text in {"skip", "skip for now", "unknown", "not sure", "i don't know", "pata nahi", "पता नहीं"}:
            t.deferred_fields.add(pending)
            intent = "discover"
    if not intent:
        if pending.startswith("public_") and not re.search(
                r"\d|income|marks|class|aay|आय|अंक|कक्षा|summary|सारांश|grade|beneficiary|son|beta|बेटा", text):
            return stop(t, local(t, "Please clarify or choose an answer.", "फिर बताएं या विकल्प चुनें।",
                                 "Dobara batayein ya option chunein.") + " " + t.pending_question)
        return None
    if intent in {"missing", "available", "expired"}:
        return None
    t.public_discovery = True
    return respond(t, pack, intent)


def after_merge(t):
    if not t.development and t.public_discovery and t.changed and not t.conflicting_facts:
        if pack := catalog.available():
            return respond(t, pack, "requirements")
    return None
