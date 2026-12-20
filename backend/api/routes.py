"""HTTP route handlers for JanSathi AI."""

from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter

from backend.api.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    LanguageOption,
    LanguagesResponse,
    RootResponse,
)
from backend.config import APP_NAME, APP_VERSION

router = APIRouter()

MOCK_RESPONSES = {
    "hi": "यह केवल परीक्षण के लिए एक mock जवाब है। अभी इसमें कोई सरकारी सेवा या छात्रवृत्ति की सलाह शामिल नहीं है।",
    "en": "This is a mock response for testing only. It does not provide government-service or scholarship recommendations.",
    "hinglish": "Yeh sirf testing ke liye mock response hai. Ismein government service ya scholarship ki recommendation nahi di jaati.",
}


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


@router.post(
    "/api/v1/chat",
    response_model=ChatResponse,
    tags=["Conversation"],
    summary="Send a temporary mock chat message",
    description=(
        "Validates a message and returns a predefined language-specific mock response. "
        "No LLM or government service is contacted, and the response contains no service recommendations."
    ),
    responses={422: {"description": "Request validation failed; citizen input is not echoed."}},
)
def mock_chat(request: ChatRequest) -> ChatResponse:
    return ChatResponse(
        success=True,
        session_id=request.session_id or uuid4(),
        language=request.language,
        response=MOCK_RESPONSES[request.language],
        current_stage="mock",
        is_mock=True,
        timestamp=datetime.now(timezone.utc),
    )
