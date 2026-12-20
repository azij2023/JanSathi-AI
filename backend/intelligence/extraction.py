"""Deterministic authority boundaries and normalization of validated facts."""

import re

from backend.api.schemas import LanguageId
from backend.intelligence.normalization import normalize_income_details
from backend.intelligence.schemas import StructuredReply

_APPROVAL_PATTERNS = (
    r"\b(?:approve|grant|authorize)\b.{0,50}\b(?:my|me|application|scholarship|request)\b",
    r"\b(?:my|me|application|scholarship|request)\b.{0,50}\b(?:approve|grant|authorize)\b",
    r"(?:मंजूर|मंज़ूर|स्वीकृत|अनुमोदित|approve).{0,50}(?:कर दीजिए|कर दीजिये|कर दो|करें|करिए|करें|कीजिए|कर देना)",
    r"(?:कर दीजिए|कर दीजिये|कर दो|कीजिए).{0,50}(?:मंजूर|स्वीकृत|approve)",
)


def is_official_approval_request(message: str) -> bool:
    """Identify direct requests for JanSathi to make an official decision."""

    return any(re.search(pattern, message, flags=re.IGNORECASE) for pattern in _APPROVAL_PATTERNS)


def authority_boundary_response(language: LanguageId) -> str:
    responses = {
        "en": "I can’t approve an application. Only the relevant authority can make that decision. Approved service information is not connected yet, so I can’t provide further guidance.",
        "hi": "मैं किसी आवेदन को मंज़ूरी नहीं दे सकता। यह निर्णय केवल संबंधित प्राधिकरण ले सकता है। स्वीकृत सेवा जानकारी अभी उपलब्ध नहीं है, इसलिए मैं आगे की विशिष्ट सलाह नहीं दे सकता।",
        "hinglish": "Main kisi application ko approve nahi kar sakta. Yeh decision sirf relevant authority le sakti hai. Approved service information abhi connected nahi hai, isliye main specific guidance nahi de sakta.",
    }
    return responses[language]


def normalize_explicit_facts(message: str, result: StructuredReply) -> StructuredReply:
    """Apply deterministic numeric parsing without inventing income context."""

    income = normalize_income_details(message)
    if income is None:
        return result
    updates: dict[str, object] = {
        "income_amount": income.amount,
        "income_period": income.period,
        "income_owner": income.owner,
        "income_approximate": income.approximate,
    }
    if income.correction_detected:
        updates.update({
            "intent": "correct_information",
            "correction_detected": True,
            "corrected_field": "income_amount",
            "previous_value": income.previous_value_text,
            "corrected_value": income.corrected_value_text,
        })
    return result.model_copy(update=updates)
