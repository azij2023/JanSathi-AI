"""Local intent routing and source-backed preparation for the public catalog."""
import re

from backend.knowledge import public_scholarships as catalog
from backend.intelligence.normalization import has_correction_cue
from backend.policy.schemas import Truth
from .questions import ask, local
from . import preparation

INTENTS = {
    "help": r"helpdesk|human (help|support)|speak with a person|insaan se baat|इंसान से बात|मानव सहायता",
    "deadline": r"deadline|last date|closing date|applications open|अंतिम तारीख|आखिरी तारीख|आवेदन.*खुले",
    "document_alternative": r"(certificate|प्रमाण पत्र).*(substitute|replace|alternative|jagah|विकल्प)|substitute.*certificate",
    "missing": r"(?:income certificate|aay pramaan patra|आय प्रमाण पत्र).*(?:nahi|nahin|नहीं|missing)|(?:don't|do not).*(?:income certificate)",
    "expired": r"(?:income certificate|आय प्रमाण पत्र).*(?:expired|समाप्त)",
    "available": r"(?:income certificate|आय प्रमाण पत्र).*(?:available|mil gaya|मिल गया)|i have (?:an? |the )?income certificate",
    "apply": r"where.*apply|how.*apply|apply.*(?:kahan|kaise)|(?:kahan|kaise).*apply|form bhar|official (?:link|portal)|आवेदन.*(?:कहाँ|कहां|कैसे)|कहाँ.*आवेदन",
    "benefit": r"how much.*(?:pay|get)|kitna mil|कितनी राशि|scholarship amount",
    "requirements": r"marks.*(?:kam|required|requirement)|eligibility conditions|कितने अंक|कितने प्रतिशत",
    "documents": r"\b(?:documents|checklist)\b|दस्तावेज़|दस्तावेज|kagaz",
    "alternatives": r"other options?|alternative scheme|aur koi option|दूसरा विकल्प",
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


def question(t):
    if not t.public_domicile and "public_domicile" not in t.deferred_fields:
        return "public_domicile", local(t, "Is the student domiciled in West Bengal?",
            "क्या विद्यार्थी पश्चिम बंगाल का मूल निवासी है?", "Kya student ka domicile West Bengal hai?")
    if t.public_domicile == "west_bengal" and not t.public_year and "public_year" not in t.deferred_fields:
        return "public_year", local(t, "Which academic year are you checking?",
            "आप किस शैक्षणिक वर्ष के बारे में पूछ रहे हैं?", "Aap kis academic year ke liye check kar rahe hain?")
    if t.public_year == "2025-26" and not t.public_board and "public_board" not in t.deferred_fields:
        return "public_board", local(t, "Which board conducted the Class 10 examination?",
            "कक्षा 10 की परीक्षा किस बोर्ड ने ली?", "Class 10 ki exam kis board se thi?")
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


def guidance(t, pack):
    """Recompute the view from current structured state on turn, report and restore."""
    if not t.public_discovery or not pack or not catalog.compatible(t):
        return None
    applicable = t.public_year == pack.academic_year and t.public_domicile == "west_bengal"
    rows = comparison(t, pack) if applicable else []
    requirements = [local(t,
        "Confirm regular enrollment in a West Bengal institution, qualifying board, year gaps, other awards and any exception with the school.",
        "स्कूल से पश्चिम बंगाल में नियमित नामांकन, परीक्षा बोर्ड, वर्ष का अंतर, अन्य छात्रवृत्ति और अपवाद की पुष्टि करें।",
        "School se West Bengal mein regular enrollment, exam board, year gap, doosri scholarship aur exceptions verify karein.")]
    if not t.public_domicile:
        requirements.append(local(t, "Domicile still needs confirmation.", "मूल निवास की पुष्टि बाकी है।",
                                  "Domicile confirm karna baaki hai."))
    if not t.public_year or t.public_year != pack.academic_year:
        requirements.append(local(t, "Confirm the rules for the intended academic year.",
                                  "जिस शैक्षणिक वर्ष के लिए आवेदन करना है, उसके नियम पूछें।",
                                  "Jis academic year ke liye apply karna hai, uske rules poochhein."))
    if t.public_board == "other":
        requirements.append(local(t, "The supplied board is outside the boards named in the scope section. Ask the helpdesk to resolve equivalent-exam wording.",
            "बताया गया बोर्ड दिशानिर्देश की सूची में नहीं है। समकक्ष परीक्षा के लिए सहायता केंद्र से पूछें।",
            "Board listed scope se bahar hai. Equivalent exam ke liye helpdesk se poochhein."))
    docs = [
        local(t, "Class 10 and last qualifying marksheets", "कक्षा 10 और अंतिम परीक्षा की अंकतालिका", "Class 10 aur last exam marksheets"),
        local(t, "Admission receipt", "प्रवेश रसीद", "Admission receipt"),
        local(t, "Domicile proof listed by the portal", "पोर्टल में सूचीबद्ध निवास प्रमाण", "Portal par listed domicile proof"),
        local(t, "Bank passbook copy for the official portal only", "बैंक पासबुक की प्रति केवल आधिकारिक पोर्टल के लिए",
              "Bank passbook copy sirf official portal ke liye"),
        local(t, "Institution declaration if the portal requires year-gap evidence", "वर्ष का अंतर होने पर पोर्टल के अनुसार संस्थान का पत्र",
              "Year gap ke liye institutional declaration agar portal maange"),
    ]
    status = t.document_statuses.get("income certificate", "unknown")
    label = {
        "missing": ("missing", "नहीं है", "nahi hai"), "available": ("reported available", "उपलब्ध बताया", "available bataya"),
        "expired": ("reported expired", "समाप्त बताया", "expired bataya"),
    }.get(status, ("availability unknown", "उपलब्धता अज्ञात", "availability maloom nahi"))
    docs.insert(2, local(t, "Family income certificate", "परिवार का आय प्रमाण पत्र", "Family income certificate") + " · " + local(t, *label))
    return {
        "scheme": pack.scheme, "authority": pack.authority, "year": pack.academic_year,
        "version": pack.version, "status": portal_text(t, pack),
        "comparisons": rows, "checks": requirements,
        "documents": docs if applicable else [],
        "next_action": local(t,
            "Confirm the cycle and route with your school or the official helpdesk. If the portal confirms a fresh intake, register with the Directorate of School Education, complete the form, upload the requested documents and review before submitting on the official portal.",
            "स्कूल या आधिकारिक सहायता केंद्र से वर्ष और आवेदन का प्रकार पूछें। नया आवेदन खुला हो तो स्कूल शिक्षा निदेशालय चुनें, फ़ॉर्म भरें, दस्तावेज़ अपलोड करें और पोर्टल पर जमा करने से पहले जाँचें।",
            "School ya official helpdesk se year aur route confirm karein. Fresh intake khula ho to Directorate of School Education chunein, form bharein, documents upload karein aur portal par submit karne se pehle review karein."),
        "links": {key: pack.sources[key] for key in ("guidelines", "application", "portal", "help")},
    }


def respond(t, pack, intent):
    card = guidance(t, pack)
    if not card:
        text = local(t,
            "This catalog covers West Bengal higher-secondary SVMCM. Ask your school or check scholarships.gov.in for other possibilities.",
            "इस सूची में पश्चिम बंगाल की उच्च माध्यमिक SVMCM योजना है। दूसरे विकल्पों के लिए स्कूल या scholarships.gov.in से पूछें।",
            "Is catalog mein West Bengal higher-secondary SVMCM hai. Doosre options ke liye school ya scholarships.gov.in check karein.")
    elif intent == "deadline":
        text = card["status"]
    elif intent == "apply":
        text = card["status"] + " " + card["next_action"]
    elif intent == "help":
        text = local(t, "Use the official helpdesk below or contact your school office.",
                     "नीचे दिए गए आधिकारिक सहायता केंद्र या अपने स्कूल से संपर्क करें।",
                     "Neeche official helpdesk ya school office se baat karein.")
    elif intent in {"missing", "expired", "document_alternative"}:
        text = local(t, "The published fresh route lists a family income certificate. No substitute was verified. See the portal's certificate format and ask the school or helpdesk about the issuing authority.",
                     "नए आवेदन की सूची में परिवार का आय प्रमाण पत्र है। किसी विकल्प की पुष्टि नहीं है। पोर्टल का प्रारूप देखें और स्कूल या सहायता केंद्र से जारी करने वाले अधिकारी के बारे में पूछें।",
                     "Fresh route mein family income certificate hai. Koi substitute verify nahi hua. Portal ka format dekhein aur issuing authority ke liye school ya helpdesk se poochhein.")
        if intent == "missing":
            text = local(t, "Income certificate marked missing.", "आय प्रमाण पत्र अनुपलब्ध दर्ज किया।",
                         "Income certificate missing mark kiya.") + " " + text
    elif intent == "available":
        text = local(t, "Income certificate marked as reported available.", "आय प्रमाण पत्र उपलब्ध के रूप में दर्ज किया।",
                     "Income certificate available mark kiya.")
    elif intent == "documents":
        text = (" · ".join(card["documents"]) or card["status"])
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
        text = pack.scheme + " · " + card["status"]
        if card["comparisons"]:
            text += " " + ". ".join(card["comparisons"]) + "."
    key, prompt = question(t) if card else ("", "")
    if t.public_year and t.public_year != pack.academic_year and card:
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


def handle(t):
    if t.development or t.selected_service_id or t.knowledge_pack_id or t.conflicting_facts:
        return None
    text = t.current_message.casefold().strip(" .!?।")
    active = t.public_discovery or t.support_requested
    intent = interpret(text, active)
    # The preparation and extraction paths own volunteered multi-fact requests.
    fact_statement = re.search(r"\b(?:income is|marks were|scored|saalana aay|percent)\b|आय है|अंक मिले", text)
    if len(text) > 125 or (re.search(r"\d", text) and (fact_statement or has_correction_cue(text))):
        intent = None
    if not catalog.enabled():
        if text == "details sahi hain" and t.pending_field == "details":
            t.confirmed_facts.update(t.confirmation_fields)
            preparation.prompt(t, "actions", local(t, "Details confirmed.", "विवरण की पुष्टि हुई।", "Details confirm ho gayi hain."))
            return "finalize"
        if text == "usamedal ye koee scholarship hai yaa nahi":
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
        if re.fullmatch(r"(?:domicile (?:is |changed to )?)?(?:west bengal|पश्चिम बंगाल|paschim bangal)", text):
            t.public_domicile = "west_bengal"
            intent = "discover"
        elif ((pending == "public_domicile" and text in {"other state", "another state", "bihar", "बिहार", "odisha", "ओडिशा"})
              or text in {"domicile is bihar", "domicile changed to bihar", "domicile is odisha"}):
            t.public_domicile = "other"
            intent = "discover"
        elif match := re.fullmatch(r"(?:academic year (?:is |changed to )?)?(20\d\d)[-–](\d\d)", text):
            t.public_year = f"{match[1]}-{match[2]}"
            intent = "requirements"
        elif text in {"wbbse", "west bengal board of secondary education", "west bengal madrasa board", "पश्चिम बंगाल माध्यमिक बोर्ड"}:
            t.public_board = "listed"
            intent = "requirements"
        elif text in {"cbse", "icse", "other board", "सीबीएसई"}:
            t.public_board = "other"
            intent = "requirements"
        elif pending.startswith("public_") and text in {"skip", "skip for now", "i don't know", "pata nahi", "पता नहीं"}:
            t.deferred_fields.add(pending)
            intent = "discover"
    if not intent:
        return None
    if intent in {"missing", "available", "expired"}:
        t.document_statuses["income certificate"] = intent
    t.public_discovery = True
    return respond(t, pack, intent)


def after_merge(t):
    if not t.development and t.public_discovery and t.changed and not t.conflicting_facts:
        if pack := catalog.available():
            return respond(t, pack, "requirements")
    return None
