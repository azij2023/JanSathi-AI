"""Deterministic, multilingual responses that do not invent service guidance."""

from __future__ import annotations

from dataclasses import dataclass

from backend.api.schemas import LanguageId
from backend.intelligence.fact_merger import MergedFacts


@dataclass(frozen=True)
class ResponseDecision:
    """Single validated decision from merged facts to a safe citizen reply."""

    intent: str
    validated_facts: dict[str, object]
    clarification_required: bool
    clarification_reason: str | None
    clarification_question: str | None
    response_type: str
    processing_route: str
    response: str


_AUTHORITY_BOUNDARY = {
    "en": "I can’t approve an application. Only the relevant authority can make that decision. Approved service information is not connected yet, so I can’t provide further guidance.",
    "hi": "मैं किसी आवेदन को मंज़ूरी नहीं दे सकता। यह निर्णय केवल संबंधित प्राधिकरण ले सकता है। स्वीकृत सेवा जानकारी अभी उपलब्ध नहीं है, इसलिए मैं आगे की विशिष्ट सलाह नहीं दे सकता।",
    "hinglish": "Main kisi application ko approve nahi kar sakta. Yeh decision sirf relevant authority le sakti hai. Approved service information abhi connected nahi hai, isliye main specific guidance nahi de sakta.",
}


def authority_boundary_response(language: LanguageId) -> str:
    return _AUTHORITY_BOUNDARY[language]


def _conflict_question(merged: MergedFacts, language: LanguageId) -> str:
    if "income_amount" in merged.conflicts:
        return {
            "en": "I heard more than one income amount. Which amount should I keep?",
            "hi": "मुझे आय की एक से अधिक रकम सुनाई दी। सही रकम कौन-सी है?",
            "hinglish": "Mujhe income ki ek se zyada amounts sunai di. Sahi amount kaunsi hai?",
        }[language]
    if "marks_percentage" in merged.conflicts:
        return {
            "en": "I heard more than one marks percentage. Which percentage is correct?",
            "hi": "मुझे अंकों के एक से अधिक प्रतिशत सुनाई दिए। सही प्रतिशत कौन-सा है?",
            "hinglish": "Mujhe marks ke ek se zyada percentages sunai diye. Sahi percentage kaunsa hai?",
        }[language]
    if "education_level" in merged.conflicts:
        return {
            "en": "I heard more than one current class. Which class are you in now?",
            "hi": "मुझे वर्तमान कक्षा के बारे में अलग-अलग जानकारी मिली। आप अभी किस कक्षा में हैं?",
            "hinglish": "Current class ke baare mein alag information mili. Aap abhi kaunsi class mein hain?",
        }[language]
    if "intent" in merged.conflicts:
        return {
            "en": "Are you asking about education support, or sharing information you already have?",
            "hi": "क्या आप शिक्षा सहायता के बारे में पूछ रहे हैं, या अपनी मौजूदा जानकारी बता रहे हैं?",
            "hinglish": "Aap education support ke baare mein pooch rahe hain, ya apni existing information share kar rahe hain?",
        }[language]
    return {
        "en": "I’m not sure I understood that correctly. Could you clarify the detail you want me to use?",
        "hi": "मुझे बात पूरी तरह स्पष्ट नहीं हुई। कृपया बताइए कि मुझे कौन-सी जानकारी लेनी चाहिए?",
        "hinglish": "Mujhe baat clear nahi hui. Please batayein, kaunsi information use karun?",
    }[language]


def _fact_confirmation(merged: MergedFacts, language: LanguageId) -> str:
    fields = merged.fields
    beneficiary = fields.get("beneficiary")
    education = fields.get("education_level")
    income = fields.get("income_amount")
    period = fields.get("income_period")
    owner = fields.get("income_owner")
    marks = fields.get("marks_percentage")
    available_documents = fields.get("available_documents")
    missing_documents = fields.get("missing_documents")

    if language == "en":
        details: list[str] = []
        if education and (not beneficiary or beneficiary.value == "self"):
            details.append(f"you are in {education.value}")
        elif beneficiary and education:
            details.append(f"your {beneficiary.value} is in {education.value}")
        if income:
            owner_text = f"{owner.value} " if owner else ""
            period_text = " per year" if period and period.value == "annual" else " per month" if period and period.value == "monthly" else ""
            amount_text = income.expression or str(income.value)
            details.append(f"{owner_text}income is {amount_text}{period_text}")
        if marks:
            details.append(f"marks are {marks.value}%")
        if available_documents:
            details.append("you have " + ", ".join(available_documents.value))
        if missing_documents:
            details.append("you said you do not have " + ", ".join(missing_documents.value))
        return "I heard that " + " and ".join(details) + ". Is that right?"

    if language == "hi":
        details = []
        if education and (not beneficiary or beneficiary.value == "self"):
            details.append(f"आप {education.value} में हैं")
        elif beneficiary and education:
            relation = {"son": "आपका बेटा", "daughter": "आपकी बेटी", "child": "आपका बच्चा",
                        "brother": "आपका भाई", "sister": "आपकी बहन"}.get(beneficiary.value, "आपका आश्रित")
            details.append(f"{relation} {education.value} में है")
        if income:
            owner_text = "परिवार की " if owner and owner.value == "family" else "व्यक्तिगत " if owner and owner.value == "personal" else ""
            period_text = " प्रति वर्ष" if period and period.value == "annual" else " प्रति माह" if period and period.value == "monthly" else ""
            details.append(f"{owner_text}आय {income.expression or income.value}{period_text} है")
        if marks:
            details.append(f"अंक {marks.value}% हैं")
        if available_documents:
            details.append("आपके पास " + ", ".join(available_documents.value) + " हैं")
        if missing_documents:
            details.append("आपने बताया कि आपके पास " + ", ".join(missing_documents.value) + " नहीं है")
        return "मैंने समझा कि " + " और ".join(details) + "। क्या यह सही है?"

    details = []
    if education and (not beneficiary or beneficiary.value == "self"):
        details.append(f"aap {education.value} mein hain")
    elif beneficiary and education:
        relation = {"son": "aapka beta", "daughter": "aapki beti", "child": "aapka bachcha",
                    "brother": "aapka bhai", "sister": "aapki behen"}.get(beneficiary.value, "aapka dependent")
        details.append(f"{relation} {education.value} mein hai")
    if income:
        owner_text = "family ki " if owner and owner.value == "family" else "personal " if owner and owner.value == "personal" else ""
        period_text = " per year" if period and period.value == "annual" else " per month" if period and period.value == "monthly" else ""
        details.append(f"{owner_text}income {income.expression or income.value}{period_text} hai")
    if marks:
        details.append(f"marks {marks.value}% hain")
    if available_documents:
        details.append("aapke paas " + ", ".join(available_documents.value) + " hain")
    if missing_documents:
        details.append("aapne bataya ki aapke paas " + ", ".join(missing_documents.value) + " nahi hai")
    return "Maine samjha ki " + " aur ".join(details) + ". Kya yeh sahi hai?"


def _response_for_intent(merged: MergedFacts, language: LanguageId) -> str:
    """Acknowledge facts and ask for clarification without making service claims."""

    values = {key: evidence.value for key, evidence in merged.fields.items()}
    intent = values.get("intent", "unknown")
    if values.get("official_approval_request") or intent == "official_approval_request":
        return authority_boundary_response(language)
    if merged.clarification_required:
        return _conflict_question(merged, language)
    if values.get("correction_detected"):
        corrected = values.get("corrected_value")
        if values.get("corrected_field") == "education_level":
            return _fact_confirmation(merged, language)
        if values.get("corrected_field") == "marks_percentage":
            if language == "en":
                return f"Thanks for the correction. I’ve updated your marks to {corrected}. Is that right?"
            if language == "hi":
                return f"सुधार के लिए धन्यवाद। मैंने संशोधित अंक {corrected} समझे हैं। क्या यह सही है?"
            return f"Correction ke liye shukriya. Maine updated marks {corrected} samjhe hain. Kya yeh sahi hai?"
        if language == "en":
            return f"Thanks for the correction. I’ve updated the amount to {corrected}. Is that right?"
        if language == "hi":
            return f"सुधार के लिए धन्यवाद। मैंने संशोधित राशि {corrected} समझी है। क्या यह सही है?"
        return f"Correction ke liye shukriya. Maine updated amount {corrected} samjha hai. Kya yeh sahi hai?"
    if intent == "greeting":
        return {
            "en": "Hello! I’m JanSathi, ready to listen.",
            "hi": "नमस्ते! मैं जनसाथी हूँ और आपकी बात सुनने के लिए तैयार हूँ।",
            "hinglish": "Namaste! Main JanSathi hoon aur aapki baat sunne ke liye taiyaar hoon.",
        }[language]
    if intent == "education_financial_assistance":
        return {
            "en": "I understand you’re looking for education support. Approved service information isn’t connected yet, so I can’t recommend a scheme or assess eligibility.",
            "hi": "मैं समझता हूँ कि आप शिक्षा सहायता ढूँढ रहे हैं। स्वीकृत सेवा जानकारी अभी उपलब्ध नहीं है, इसलिए मैं किसी योजना की सलाह या पात्रता का आकलन नहीं कर सकता।",
            "hinglish": "Samajh gaya ki aap education support dhoondh rahe hain. Approved service information abhi connected nahi hai, isliye main scheme recommend ya eligibility assess nahi kar sakta.",
        }[language]
    if intent == "document_inquiry":
        return {
            "en": "I can note documents you mention, but I can’t say which documents are required without approved service information.",
            "hi": "आप जिन दस्तावेज़ों का ज़िक्र करेंगे, मैं उन्हें नोट कर सकता हूँ। स्वीकृत सेवा जानकारी के बिना मैं आवश्यक दस्तावेज़ नहीं बता सकता।",
            "hinglish": "Aap jin documents ka zikr karenge, main note kar sakta hoon. Approved service information ke bina main required documents nahi bata sakta.",
        }[language]
    if intent == "service_inquiry":
        return {
            "en": "I can help clarify what you’re looking for, but approved service information isn’t connected yet. What would you like to understand?",
            "hi": "मैं आपकी ज़रूरत समझने में मदद कर सकता हूँ, लेकिन स्वीकृत सेवा जानकारी अभी उपलब्ध नहीं है। आप क्या जानना चाहते हैं?",
            "hinglish": "Main samajhne mein help kar sakta hoon ki aapko kya chahiye, lekin approved service information abhi connected nahi hai. Aap kya jaana chahte hain?",
        }[language]
    if intent == "unsupported_request":
        return {
            "en": "I can’t provide unverified service or policy information. No approved information is connected yet.",
            "hi": "मैं अपुष्ट सेवा या नीति संबंधी जानकारी नहीं दे सकता। स्वीकृत जानकारी अभी जुड़ी नहीं है।",
            "hinglish": "Main unverified service ya policy information nahi de sakta. Approved information abhi connected nahi hai.",
        }[language]
    if intent == "provide_information" and any(key in values for key in (
        "income_amount", "education_level", "marks_percentage", "available_documents", "missing_documents"
    )):
        return _fact_confirmation(merged, language)
    if intent == "clarification":
        return _conflict_question(merged, language)
    return {
        "en": "Could you tell me whether you’re asking about a service, or sharing information you already have?",
        "hi": "क्या आप किसी सेवा के बारे में पूछ रहे हैं, या अपनी मौजूदा जानकारी साझा कर रहे हैं?",
        "hinglish": "Aap kisi service ke baare mein pooch rahe hain, ya apni existing information share kar rahe hain?",
    }[language]


def build_response_decision(
    merged: MergedFacts,
    language: LanguageId,
    processing_route: str,
) -> ResponseDecision:
    """Build response text and its clarification metadata from the same decision."""

    validated_facts = {key: evidence.value for key, evidence in merged.fields.items()}
    intent = str(validated_facts.get("intent", "unknown"))
    response = _response_for_intent(merged, language)
    clarification_required = False
    clarification_reason = None
    clarification_question = None
    response_type = "service_guidance"

    if intent == "official_approval_request":
        response_type = "refusal"
    elif merged.clarification_required:
        response_type = "clarification"
        clarification_required = True
        clarification_reason = next(iter(merged.conflicts), "conflicting_facts")
        clarification_question = response
    elif intent == "correct_information" or validated_facts.get("correction_detected"):
        response_type = "confirmation"
    elif intent == "greeting":
        response_type = "acknowledgement"
    elif intent == "unsupported_request":
        response_type = "refusal"
    elif intent == "service_inquiry":
        response_type = "clarification"
        clarification_required = True
        clarification_reason = "service_topic_unspecified"
        clarification_question = {
            "en": "What would you like to understand?",
            "hi": "आप क्या समझना चाहते हैं?",
            "hinglish": "Aap kya samajhna chahte hain?",
        }[language]
    elif intent == "clarification" or intent == "unknown":
        response_type = "technical_fallback" if processing_route == "deterministic_fallback" else "clarification"
        clarification_required = True
        clarification_reason = "intent_unclear"
        clarification_question = response
    elif intent == "provide_information":
        response_type = "confirmation" if any(
            key in validated_facts for key in (
                "income_amount", "education_level", "marks_percentage", "available_documents", "missing_documents"
            )
        ) else "acknowledgement"

    return ResponseDecision(
        intent=intent,
        validated_facts=validated_facts,
        clarification_required=clarification_required,
        clarification_reason=clarification_reason,
        clarification_question=clarification_question,
        response_type=response_type,
        processing_route=processing_route,
        response=response,
    )


def build_safe_response(merged: MergedFacts, language: LanguageId) -> str:
    """Compatibility wrapper for callers that need only response text."""

    return build_response_decision(merged, language, "deterministic").response
