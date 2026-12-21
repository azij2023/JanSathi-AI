from .schemas import Status as S

TEXT = {
    S.APPEARS_SATISFIED: ("appears satisfied", "शर्त पूरी होती दिखती है", "condition meet hoti lagti hai"),
    S.APPEARS_UNSATISFIED: ("does not appear satisfied", "शर्त पूरी होती नहीं दिखती", "condition meet nahi hoti lagti"),
    S.INFORMATION_MISSING: ("information is missing", "जानकारी बाकी है", "information baaki hai"),
    S.CLARIFICATION_REQUIRED: ("please clarify", "कृपया स्पष्ट करें", "please clarify karein"),
    S.NOT_APPLICABLE: ("does not apply", "लागू नहीं है", "laagu nahi hai"),
    S.HUMAN_REVIEW: ("needs human review", "मानव समीक्षा आवश्यक है", "human review zaroori hai"),
}
ACTION = {S.INFORMATION_MISSING: "collect_information", S.CLARIFICATION_REQUIRED: "confirm_information",
          S.HUMAN_REVIEW: "request_human_review"}


def explain(status, language):
    return TEXT[status][("en", "hi", "hinglish").index(language)]


def render(assessments, requirements, language):
    labels = {r["requirement_id"]: r["display_name"]["hi" if language == "hi" else "en"] for r in requirements}
    parts = [f"{labels[r.requirement_id]}: {explain(r.assessment_status, language)}." for r in assessments]
    parts.append({"en": "Final verification rests with the authorized institution.",
                  "hi": "अंतिम पुष्टि अधिकृत संस्था करेगी।",
                  "hinglish": "Final verification authorized institution karega."}[language])
    return " ".join(parts)
