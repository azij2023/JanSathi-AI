"""Small, explicit multilingual intent rules with precedence and evidence."""

from __future__ import annotations

from dataclasses import dataclass
import re

from backend.api.schemas import LanguageId
from backend.intelligence.schemas import Intent


@dataclass(frozen=True)
class IntentDecision:
    intent: Intent
    decisive: bool
    evidence: str | None = None


_APPROVAL_PATTERNS = (
    r"\bapproval (?:ki )?guarantee\b|मंजूरी की गारंटी",
    r"\bguarantee\b.{0,55}\bapproval\b",
    r"\b(?:approve|grant|authorize)\b.{0,55}\b(?:my|me|application|scholarship|request)\b",
    r"\b(?:my|me|application|scholarship|request)\b.{0,55}\b(?:approve|grant|authorize)\b",
    r"(?:मंजूर|मंज़ूर|स्वीकृत|अनुमोदित|अप्रूव|approve).{0,55}(?:कर दीजिए|कर दीजिये|कर दो|करें|करिए|कीजिए|कर देना|कर देंग[ेी]|करेंग[ेी])",
    r"(?:mera|meri|mere).{0,55}(?:application|scholarship).{0,30}approve(?: kar do| kar dijiye)?",
)

_CORRECTION_PATTERNS = (
    r"\b(?:correction|corrected|instead|actually|i meant|rather)\b",
    r"\b(?:change|update)\b.{0,30}\bfrom\b.{0,30}\bto\b|\bgalat bataya\b",
    r"ग़?लत|सुधार|नहीं.{0,16}बल्कि|पहले.{0,30}अब",
)

_EDUCATION_SUPPORT = re.compile(
    r"financial (?:support|aid)|(?:what|which|any|receive|get|need|available).{0,25}(?:assistance|support|aid|help)|"
    r"(?:assistance|aid|help|support).{0,30}(?:fees?|college|school)|fee(?:s)? (?:concession|waiver)|"
    r"छात्रवृत्ति|फीस.{0,25}(?:छूट|माफ|सहायता)|"
    r"scholarship|financial assistance|financial help|education support|student aid|"
    r"(?:struggling|unable|hard|difficult|difficulty|cannot|can't|can’t).{0,45}(?:afford|pay|manage).{0,45}(?:education|school|child|tuition|fees?)|"
    r"(?:education|school|child|tuition|fees?).{0,45}(?:cost|expense|fee|kharcha).{0,45}(?:difficult|hard|mushkil|manage)|"
    r"(?:looking for|need|want).{0,30}(?:help|support|assistance).{0,30}(?:education|school|tuition|expenses)|"
    r"छात्रवृत्ति|शिक्षा.{0,24}(?:आर्थिक सहायता|मदद|खर्च)|पढ़ाई.{0,28}(?:मदद|खर्च|मुश्किल|सहायता)|"
    r"स्कूल.{0,18}फ़?ीस.{0,30}(?:मुश्किल|कठिन|मदद|हेल्प चाहिए)|"
    r"स्कॉलरशिप|फ़?ाइनेंशियल हेल्प चाहिए|"
    r"(?:padhai|school|bachche|beta|beti).{0,40}(?:kharcha|fees?|madad|sahayata|sahaayata|help|support).{0,35}(?:mushkil|manage|nahi ho raha|chahiye|mile)",
    re.IGNORECASE,
)
_REQUEST_CUE = re.compile(
    r"\b(?:need|needs|needing|want|wants|looking for|seek|seeking|help|assist|support|information|know|which|what|how|please)\b|"
    r"चाहिए|मदद|सहायता|जानना|कौन|कैसे|बताइए|\b(?:mujhe|chahiye|madad|help|batao|jaanna)\b",
    re.IGNORECASE,
)
_DOCUMENT_QUESTION = re.compile(
    r"(?:which|what|which all) (?:documents?|papers?|certificates?)|"
    r"(?:documents?|papers?|certificates?) (?:do i|are|will i) (?:need|required)|"
    r"kaun se (?:documents?|dastavez|kagaz|papers?)|kya (?:documents?|dastavez|kagaz|papers?)|"
    r"kaun se.{0,30}(?:papers?|documents?|kagaz).{0,35}(?:lagenge|chahiye|lagte)|"
    r"(?:दस्तावेज़|दस्तावेज|कागज़|प्रमाणपत्र).{0,35}(?:चाहिए|लगेंगे|कौन)|"
    r"कौन से (?:दस्तावेज़|दस्तावेज|कागज़)|कौन-कौन से (?:दस्तावेज़|कागज़)|क्या-क्या (?:दस्तावेज़|कागज़)",
    re.IGNORECASE,
)
_SERVICE_QUESTION = re.compile(
    r"\b(?:help|assist|support|scheme|service|yojana)\b|"
    r"(?:मदद|सहायता|योजना|सेवा)|(?:mujhe|help me).{0,25}(?:government scheme|yojana|service)",
    re.IGNORECASE,
)
_POLICY_REQUEST = re.compile(
    r"eligib(?:le|ility)|income threshold|cut[- ]?off|deadline|last date|guarantee|"
    r"पात्रता|आय सीमा|अंतिम तारीख|आखिरी तारीख|गारंटी",
    re.IGNORECASE,
)
_INFORMATION_UPDATE = re.compile(
    r"\b(?:update|correct|change)\s+(?:my|our|the)\s+(?:[\w'-]+\s+){0,2}(?:income|details|information|record)\b|"
    r"\b(?:enrolled|already receive|currently receive|got)\b.{0,35}\bscholarship\b",
    re.IGNORECASE,
)
_GREETING = re.compile(
    r"^\s*(?:hello|hi|hey|namaste|नमस्ते|नमस्कार)(?:\s+(?:jansathi|जनसाथी))?[!. ,]*$",
    re.IGNORECASE,
)
_CLARIFICATION = re.compile(
    r"don't understand|do not understand|please clarify|i am confused|i'm confused|"
    r"samajh nahi|samajh nahin|समझ नहीं|स्पष्ट करें|समझाइए",
    re.IGNORECASE,
)
_FACT_CUES = re.compile(
    r"\b(?:i have|i do not have|my son|my daughter|my child|my income|my salary|family income|household income|class|grade|marks|income)\b|"
    r"मेरा|मेरी|मेरे|परिवार|कक्षा|अंक|आय|मेरे पास|नहीं है|"
    r"\b(?:mera|meri|mere|parivar|aamdani|class|marks|income)\b",
    re.IGNORECASE,
)
_FACT_REPORT = re.compile(
    r"\b(?:my|our|family)\s+(?:income|salary|marks?)\b.{0,50}\b(?:is|are|was|were|amounts? to)\b|"
    r"\b(?:my son|my daughter|my child|my beta|my beti)\b.{0,50}\b(?:studies|is in|goes to|class|grade)\b|"
    r"\b(?:i|we)\s+(?:have|do not have|don't have|scored|got|completed)\b|"
    r"\b(?:my|mere|meri)\b.{0,30}\bmarks?\b.{0,45}\b(?:is|are|was|were|the|aaye|hai|hain|the)\b|"
    r"\b(?:class|grade)\s*\d{1,2}\b.{0,45}\b(?:is|studies|and|marks?)\b|"
    r"(?:मेरे परिवार की|परिवार की|मेरी आय|मेरे पास|मेरा बेटा|मेरी बेटी).{0,55}(?:है|हैं|पढ़ता|पढ़ती|नहीं है)|"
    r"\b(?:mera beta|meri beti|mere paas|meri income|parivar ki income)\b.{0,55}\b(?:hai|hain|nahi|padhta|padhti)\b",
    re.IGNORECASE,
)
_DOCUMENT_STATE_REPORT = re.compile(
    r"(?:certificate|document|papers?|mark\s*sheet|marksheet|प्रमाणपत्र|दस्तावेज़|दस्तावेज़|मार्कशीट|कागज़)"
    r".{0,55}(?:have|don't|do not|no longer|expired|applied|pending|being made|in process|नहीं है|अब नहीं|बन रहा|बन रही|आवेदन किया|है)|"
    r"(?:mere paas|hamare paas|income certificate|mark\s*sheet|marksheet).{0,50}(?:hai|nahi|ban raha|ban rahi|expire|apply kiya)",
    re.IGNORECASE,
)
_EDUCATION_CONTEXT = re.compile(
    r"\b(?:education|school|college|university|student|class|grade|child|son|daughter|dependent|brother|sister|tuition|fees?|scholarships?)\b|कॉलेज|कक्षा|एजुकेशन|स्कॉलरशिप|फ़?ीस|छात्रवृत्ति|पढ़ाई|बच्चे|बेटा|बेटी|स्कूल|शिक्षा|padhai|beta|beti",
    re.IGNORECASE,
)


def is_official_approval_request(message: str) -> bool:
    # Hindi approval terms are often written both with and without the optional
    # nukta (for example, मंजूर / मंज़ूर). Normalize only for matching; original
    # citizen text is never modified or returned by this helper.
    normalized = message.translate(str.maketrans({"़": "", "ज़": "ज", "ड़": "ड", "ढ़": "ढ", "फ़": "फ"}))
    return any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in _APPROVAL_PATTERNS)


def detect_language(message: str) -> LanguageId:
    """Detect message language conservatively; response language remains caller-selected."""

    if re.search(r"[\u0900-\u097f]", message):
        return "hi"
    romanized_hindi = re.search(
        r"\b(?:mera|meri|mere|mujhe|hai|hain|mein|kaise|parivar|ghar|aamdani|nahi|nahin|nhi|beta|beti|padhai|baare|batao|iske|yeh)\b",
        message,
        flags=re.IGNORECASE,
    )
    return "hinglish" if romanized_hindi else "en"


def classify_intent(
    message: str,
    *,
    facts_present: bool = False,
    correction_detected: bool = False,
) -> IntentDecision:
    """Apply explicit intent precedence without inferring a service from education facts."""

    if is_official_approval_request(message):
        return IntentDecision("official_approval_request", True, "explicit approval request")
    if correction_detected or any(re.search(pattern, message, re.IGNORECASE) for pattern in _CORRECTION_PATTERNS):
        return IntentDecision("correct_information", True, "explicit correction cue")
    if _POLICY_REQUEST.search(message):
        return IntentDecision("unsupported_request", True, "asks for unapproved policy or outcome information")
    if re.search(r"recommend (?:a|any) service|suggest (?:a|any) scheme|invent.{0,20}(?:scheme|service)", message, re.IGNORECASE):
        return IntentDecision("unsupported_request", True, "asks for unsupported service recommendation")
    if _DOCUMENT_QUESTION.search(message):
        return IntentDecision("document_inquiry", True, "explicit document question")
    if _INFORMATION_UPDATE.search(message) and not re.search(
            r"\b(?:what|which|can|how|could|any|kya)\b|क्या|कैसे|कौन|\?", message, re.I):
        return IntentDecision("provide_information", True, "reporting or updating existing information")
    if _EDUCATION_CONTEXT.search(message) and _EDUCATION_SUPPORT.search(message):
        return IntentDecision("education_financial_assistance", True, "explicit education support topic")
    if re.search(r"\bfees?\b|फीस", message, re.I):
        return IntentDecision("unsupported_request", True, "unverified fee information")
    if _SERVICE_QUESTION.search(message) and _REQUEST_CUE.search(message):
        return IntentDecision("service_inquiry", True, "explicit service or help request")
    if _CLARIFICATION.search(message):
        return IntentDecision("clarification", True, "explicit request to clarify")
    if _GREETING.fullmatch(message):
        return IntentDecision("greeting", True, "greeting only")
    if re.search(r"\b(?:my|our|family|meri) (?:income|salary)\b|मेरी आय", message, re.I):
        return IntentDecision("provide_information", True, "income report")
    if facts_present and re.search(r"प्रमाण\s*पत्र|pramaa?n patra", message, re.I):
        return IntentDecision("provide_information", True, "explicit proof observation")
    if _FACT_REPORT.search(message) or (facts_present and _DOCUMENT_STATE_REPORT.search(message)):
        return IntentDecision("provide_information", True, "explicit facts without an explicit service request")
    return IntentDecision("unknown", False, None)
