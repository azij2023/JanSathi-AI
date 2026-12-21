"""Reviewed report text. Original source quotations never pass through these templates."""
from backend.workflow.questions import LABELS

WARNING = "DEMONSTRATION ONLY — FICTIONAL SERVICE"
TEXT = {
    "warning": (WARNING, "केवल प्रदर्शन हेतु — काल्पनिक सेवा", "Sirf demo ke liye — Kalpanik service"),
    "mock": ("MOCK APPLICATION — NOT SUBMITTED", "नमूना आवेदन — जमा नहीं किया गया है",
             "Sample Application — Submit nahi kiya gaya hai"),
    "authority": ("Based on self-reports. JanSathi AI cannot verify documents or decide eligibility. Only an authorized institution can decide.",
                  "यह जानकारी आपके बयानों पर आधारित है। जनसाथी एआई दस्तावेज़ सत्यापित नहीं करता और पात्रता तय नहीं करता। निर्णय अधिकृत संस्था लेगी।",
                  "Yeh aapki batayi details hain. JanSathi AI documents verify ya eligibility decide nahi karta. Faisla authorized institution karega."),
    "destination": ("No authorized referral destination is available.", "अधिकृत समीक्षा केंद्र की जानकारी उपलब्ध नहीं है।",
                    "Authorized review ke liye destination available nahi hai."),
    "unavailable": ("No approved service information is available. Requirements and readiness have not been assessed.",
                    "स्वीकृत सेवा जानकारी उपलब्ध नहीं है। शर्तों और तैयारी का आकलन नहीं हुआ है।",
                    "Approved service details available nahi hain. Requirements aur readiness assess nahi hui hain."),
    "changed": ("The pathway, version or evidence could not be confirmed. Previous results are withheld.",
                "सेवा, संस्करण या स्रोत की पुष्टि नहीं हुई। पिछले परिणाम हटा दिए गए हैं।",
                "Service, version ya evidence confirm nahi hua. Purane results nahi dikhaye gaye hain."),
    "prepare": ("Review your details with the assistant", "सहायक के साथ अपनी जानकारी जाँचें", "Assistant ke saath details check karein"),
    "collect": ("Provide the missing information", "बाकी जानकारी दें", "Missing details batayein"),
    "clarify": ("Confirm your details", "अपनी जानकारी की पुष्टि करें", "Details confirm karein"),
    "review": ("Request authorized review", "अधिकृत समीक्षा लें", "Authorized review lein"),
    "required": ("Service requirement", "सेवा की ज़रूरत", "Service ki zaroorat"),
    "manual": ("No automatic rule", "स्वचालित नियम उपलब्ध नहीं", "Automatic rule nahi hai"),
    "missing": ("Missing documents", "छूटे दस्तावेज़", "Missing documents"),
    "open": ("Needs attention", "ध्यान दें", "Dhyan dein"),
    "year": ("per year", "प्रति वर्ष", "har saal"),
}
FIELDS = {**LABELS,
          "academic_record_state": ("academic record", "शैक्षणिक रिकॉर्ड", "academic record"),
          "waiver": ("waiver", "छूट", "chhoot")}
DOCUMENTS = {"Aadhaar card": "आधार कार्ड", "marksheet": "अंकपत्र", "admission certificate": "प्रवेश प्रमाण पत्र",
             "income certificate": "आय प्रमाण पत्र", "birth certificate": "जन्म प्रमाण पत्र",
             "bank passbook": "बैंक पासबुक", "school ID": "विद्यालय पहचान पत्र",
             "residence certificate": "निवास प्रमाण पत्र", "certificate": "प्रमाण पत्र"}


def local(language, key):
    return TEXT[key][("en", "hi", "hinglish").index(language)]


def label(language, field):
    return FIELDS[field][("en", "hi", "hinglish").index(language)] if field in FIELDS else field.replace("_", " ")


def name(language, names):
    return names["hi"] if language == "hi" and names.get("hi") else names["en"]
