"""HTTP route handlers for JanSathi AI."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, HTTPException

from backend.api.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    LanguageOption,
    LanguagesResponse,
    RootResponse,
)
from backend.config import APP_NAME, APP_VERSION
from backend.intelligence.extraction import authority_boundary_response, is_official_approval_request
from backend.intelligence.llm import LLMServiceError, generate_reply

router = APIRouter()

@router.get(
    "/",
    response_model=RootResponse,
    tags=["System"],
    summary="API welcome and status",
    description="Returns basic application metadata. It does not expose configuration or credentials.",
)
def read_root() -> RootResponse:
    return RootResponse(
        application_name=APP_NAME,
        version=APP_VERSION,
        status="running",
        documentation_url="/docs",
    )


@router.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"],
    summary="Check local application availability",
    description="A local process health check; it does not contact external services.",
)
def read_health() -> HealthResponse:
    return HealthResponse(status="healthy", version=APP_VERSION, timestamp=datetime.now(timezone.utc))


@router.get(
    "/api/v1/languages",
    response_model=LanguagesResponse,
    tags=["Conversation"],
    summary="List planned conversation languages",
    description="Lists planned language identifiers only. Speech recognition and synthesis integration are not operational yet.",
)
def read_languages() -> LanguagesResponse:
    return LanguagesResponse(
        languages=[
            LanguageOption(id="hi", display_name="Hindi", browser_speech_locale="hi-IN"),
            LanguageOption(id="en", display_name="English", browser_speech_locale="en-IN"),
            LanguageOption(
                id="hinglish",
                display_name="Hinglish",
                browser_speech_locale=None,
                note="Internal application identifier; not a standard browser speech locale.",
            ),
        ],
        speech_processing_status="not_operational",
        description="These are planned conversation options; speech processing is not yet available.",
    )


def _safe_ai_error(language: str, kind: str) -> tuple[int, str]:
    messages = {
        "en": {
            "authentication": (502, "The AI service is not configured correctly. Please try again later."),
            "provider_request": (502, "The AI service could not process this request. Please try again later."),
            "invalid_output": (502, "A safe response could not be prepared. Please try again."),
            "rate_limit": (503, "The AI service is busy. Please try again shortly."),
            "timeout": (504, "The request took too long. Please try again."),
            "unavailable": (503, "The AI service is temporarily unavailable. Please try again shortly."),
        },
        "hi": {
            "authentication": (502, "AI सेवा का कॉन्फ़िगरेशन सही नहीं है। कृपया बाद में फिर कोशिश करें।"),
            "provider_request": (502, "AI सेवा इस अनुरोध को पूरा नहीं कर सकी। कृपया बाद में फिर कोशिश करें।"),
            "invalid_output": (502, "सुरक्षित जवाब तैयार नहीं हो सका। कृपया फिर कोशिश करें।"),
            "rate_limit": (503, "AI सेवा अभी व्यस्त है। कृपया थोड़ी देर बाद फिर कोशिश करें।"),
            "timeout": (504, "अनुरोध में अधिक समय लगा। कृपया फिर कोशिश करें।"),
            "unavailable": (503, "AI सेवा अभी उपलब्ध नहीं है। कृपया थोड़ी देर बाद फिर कोशिश करें।"),
        },
        "hinglish": {
            "authentication": (502, "AI service ka configuration sahi nahi hai. Please baad mein try karein."),
            "provider_request": (502, "AI service request complete nahi kar saki. Please baad mein try karein."),
            "invalid_output": (502, "Safe response taiyaar nahi ho saka. Please dobara try karein."),
            "rate_limit": (503, "AI service abhi busy hai. Thodi der baad try karein."),
            "timeout": (504, "Request mein zyada waqt laga. Please dobara try karein."),
            "unavailable": (503, "AI service abhi available nahi hai. Thodi der baad try karein."),
        },
    }
    return messages[language].get(kind, messages[language]["unavailable"])


@router.post(
    "/api/v1/chat",
    response_model=ChatResponse,
    tags=["Conversation"],
    summary="Send a multilingual citizen chat message",
    description=(
        "Uses deterministic fact extraction first and a compact strict Groq intent classifier only when meaning remains ambiguous. "
        "If the provider is unavailable, a deterministic fallback is labelled as non-AI. "
        "No approved government information pack is connected, so specific service guidance and eligibility advice are not provided."
    ),
    responses={
        422: {"description": "Request validation failed; citizen input is not echoed."},
        502: {"description": "The provider rejected configuration or returned unusable output."},
        503: {"description": "The provider is unavailable or rate-limited."},
        504: {"description": "The provider request timed out."},
    },
)
async def chat(request: ChatRequest) -> ChatResponse:
    if is_official_approval_request(request.message):
        return ChatResponse(
            success=True,
            session_id=request.session_id or uuid4(),
            language=request.language,
            response=authority_boundary_response(request.language),
            current_stage="authority_boundary",
            is_mock=True,
            timestamp=datetime.now(timezone.utc),
        )

    try:
        generated = await generate_reply(request.message, request.language)
    except LLMServiceError as error:
        status_code, detail = _safe_ai_error(request.language, error.kind)
        raise HTTPException(status_code=status_code, detail=detail) from None

    return ChatResponse(
        success=True,
        session_id=request.session_id or uuid4(),
        language=request.language,
        response=generated.analysis.citizen_response,
        current_stage=generated.current_stage,
        is_mock=generated.is_mock,
        timestamp=datetime.now(timezone.utc),
    )
