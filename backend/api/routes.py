"""HTTP route handlers for JanSathi AI."""

import asyncio
import os
from contextvars import ContextVar
from backend.intelligence import citizen, experiment, voice_pilot
from backend.api.schemas import VoiceApproval
from backend.knowledge.public_scholarships import available as public_catalog
from backend.workflow.scholarships import guidance as scholarship_guidance
from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID, uuid4
from hashlib import sha256

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, Request, Response, Body
from starlette.concurrency import run_in_threadpool

from backend import config
from backend.workflow.suggestions import StaleChoice, expected
from backend.database.session_repository import SQLiteSessions
from backend.database.schemas import Consent, ResumeInfo, SavedInfo
from backend.api.schemas import (
    ChatRequest,
    ChatResponse,
    HealthResponse,
    LanguageOption,
    LanguagesResponse,
    RootResponse,
    TranscriptionLanguage,
    TranscriptionResponse,
)
from backend.config import APP_NAME, APP_VERSION
from backend.intelligence.llm import LLMServiceError, generate_reply as classify
from backend.reports.schemas import CaseFile
from backend.reports.service import get_case_report
from backend.workflow.state import Language
from backend.workflow.service import Workflow
from backend.workflow.memory import SessionUnavailable
from backend.voice.audio_validation import AudioValidationError, decode_audio
from backend.voice.roman import roman_hindi
from backend.voice.transcription import TranscriptionServiceError, transcribe_audio

router = APIRouter()
_local_only = ContextVar("citizen_local_only", default=False)


async def generate_reply(message, language):
    # No HTTP flag authorizes legacy inference. Only the gated graph node may dispatch.
    return await classify(message, language, retry_transient=False, allow_provider=False)


async def _generate(message, language):
    if _local_only.get():
        return await classify(message, language, allow_provider=False)
    return await generate_reply(message, language)


workflow = Workflow(_generate, repository=SQLiteSessions(config.DATABASE_PATH) if config.PERSISTENCE_ENABLED else None)


def _cookie(http, response, token, max_age=None):
    response.set_cookie("jansathi_owner", token, httponly=True, samesite="strict", max_age=max_age,
                        secure=http.url.scheme == "https")


def _store():
    if not config.PERSISTENCE_ENABLED or not workflow.repository:
        raise HTTPException(503, "Saving is disabled.")
    return workflow.repository


def _owner(http: Request, response: Response) -> str:
    origin = http.headers.get("origin")
    if (origin and origin not in config.CORS_ORIGINS) or http.headers.get("sec-fetch-site") == "cross-site":
        raise HTTPException(403, "Untrusted request origin.")
    authorization = http.headers.get("authorization", "")
    if authorization and not authorization.startswith("Session "):
        raise HTTPException(403, "Invalid session binding.")
    token = authorization[8:] if authorization.startswith("Session ") else http.cookies.get("jansathi_owner")
    if not token:
        token = str(uuid4())
        if http.url.path == "/api/v1/chat":
            _cookie(http, response, token)
    try:
        if UUID(token).version != 4:
            raise ValueError
    except ValueError:
        raise HTTPException(403, "Invalid session binding.") from None
    response.headers["Cache-Control"] = "no-store"
    return sha256(token.encode()).hexdigest()


def _pilot_owner(owner: str) -> bool:
    return owner == os.getenv("JANSATHI_PILOT_OWNER_SHA256", "")


@router.get("/api/v1/citizen-intelligence")
def intelligence(http: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if experiment.configured() and not _pilot_owner(_owner(http, response)):
        return {"enabled": False}
    status = experiment.status()
    if status["enabled"] and voice_pilot.enabled():
        status.update(voice=True, wait=experiment.remaining_wait())
    elif status["enabled"]:
        status["example"] = experiment.EXAMPLE
    return status


@router.post("/api/v1/voice-approval")
def approve_voice(req: VoiceApproval, http: Request, response: Response):
    owner = _owner(http, response)
    if not _pilot_owner(owner) or not voice_pilot.enabled() or not req.synthetic_only:
        voice_pilot.revoke(owner)
        raise HTTPException(403, "Owner review required")
    if not experiment.status()["enabled"] or experiment.remaining_wait():
        voice_pilot.revoke(owner)
        raise HTTPException(409, "Wait or continue locally")
    token = voice_pilot.issue(owner, req)
    if not token:
        raise HTTPException(422, "Outside the synthetic pilot vocabulary. Use local mode.")
    return {"approval": token}


@router.delete("/api/v1/voice-approval", status_code=204)
def revoke_voice(http: Request, response: Response):
    voice_pilot.revoke(_owner(http, response))


@router.get("/api/v1/citizen-context")
def citizen_context(response: Response):
    response.headers["Cache-Control"] = "no-store"
    pack = public_catalog()
    return {"mode": "public" if config.CITIZEN_SERVICE_MODE == "public" else "competition",
            "version": pack.version if pack else None}


@router.post("/api/v1/chat/reset", status_code=204)
async def reset_chat(http: Request, response: Response, session_id: UUID | None = Body(None, embed=True),
                     revision: int | None = Body(None, embed=True, ge=1)):
    owner = _owner(http, response)
    voice_pilot.revoke(owner)
    await workflow.reset(owner, session_id, revision)


@router.get("/api/v1/sessions")
async def list_sessions(http: Request, response: Response):
    owner = _owner(http, response)
    if not config.PERSISTENCE_ENABLED or not workflow.repository:
        return {"enabled": False, "sessions": [], "retention_days": None}
    store = _store()
    sessions = await asyncio.to_thread(store.list_owned_sessions, owner)
    return {"enabled": True, "retention_days": store.days, "sessions": sessions}


@router.get("/api/v1/sessions/{session_id}/report", response_model=CaseFile)
async def session_report(session_id: UUID, http: Request, response: Response, language: Language | None = None):
    owner = _owner(http, response)
    if workflow.development:
        raise HTTPException(404, "Report unavailable.")
    response.headers["Cache-Control"] = "private, no-store"
    return await get_case_report(workflow, owner, session_id, language)


@router.post("/api/v1/sessions/{session_id}/save", response_model=SavedInfo)
async def save_progress(session_id: UUID, request: Consent, http: Request, response: Response):
    owner = _owner(http, response)
    if not request.consent:
        raise HTTPException(422, "Explicit consent is required.")
    store = _store()
    voice_pilot.revoke(owner)
    saved = await workflow.save_progress(owner, session_id, consent=request.consent)
    if "authorization" not in http.headers:
        _cookie(http, response, http.cookies["jansathi_owner"], store.days * 86400)
    return saved


@router.post("/api/v1/sessions/{session_id}/resume", response_model=ResumeInfo)
async def resume_progress(session_id: UUID, http: Request, response: Response):
    _store()
    owner = _owner(http, response)
    voice_pilot.revoke(owner)
    return await workflow.resume(owner, session_id)


@router.delete("/api/v1/sessions/{session_id}", status_code=204)
async def delete_progress(session_id: UUID, http: Request, response: Response):
    _store()
    owner = _owner(http, response)
    voice_pilot.revoke(owner)
    await workflow.delete_saved(owner, session_id)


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
    summary="List multilingual conversation languages",
    description="Lists conversation identifiers and their language metadata. Local speech transcription is available; speech synthesis is not implemented.",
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
        speech_processing_status="local_transcription_available",
        description="Conversation language options are planned. Short speech recordings can be transcribed locally; text-to-speech is not available.",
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
        "Local processing is the default. The development-only Groq experiment requires "
        "separate synthetic consent, an approved text and server authorization. "
        "Proposals require confirmation. Only the configured knowledge scope can supply guidance."
    ),
    responses={
        422: {"description": "Request validation failed; citizen input is not echoed."},
        502: {"description": "The provider rejected configuration or returned unusable output."},
        503: {"description": "The provider is unavailable or rate-limited."},
        504: {"description": "The provider request timed out."},
    },
)
async def chat(request: ChatRequest, http: Request, response: Response) -> ChatResponse:
    owner = _owner(http, response)
    opted_in = request.synthetic_consent and not request.local_only and not request.selection
    if opted_in and experiment.configured() and not _pilot_owner(owner):
        raise HTTPException(403, "Use the supervised pilot window.")
    reviewed = opted_in and voice_pilot.enabled()
    if reviewed:
        if not voice_pilot.consume(owner, request):
            raise HTTPException(409, "Review the current synthetic draft again.")
    else:
        voice_pilot.revoke(owner)
        if request.approval:
            raise HTTPException(409, "Approval no longer active.")
    proof = voice_pilot.approved.set(voice_pilot.digest(request.message) if reviewed else None)
    consent = citizen.requested.set(opted_in)
    token = _local_only.set(request.local_only or request.synthetic_consent)
    try:
        turn = await workflow.run(owner, request.message, request.language, request.session_id,
                                  revision=request.revision, selection=request.selection)
        if turn.saved_revision:
            response.headers["X-Session-Revision"] = str(turn.saved_revision)
    except StaleChoice:
        raise HTTPException(409, "Question changed") from None
    except SessionUnavailable:
        raise HTTPException(409, "Session unavailable. Restart the conversation.") from None
    except LLMServiceError as error:
        status_code, detail = _safe_ai_error(request.language, error.kind)
        raise HTTPException(status_code=status_code, detail=detail) from None
    finally:
        voice_pilot.approved.reset(proof)
        citizen.requested.reset(consent)
        _local_only.reset(token)
    return ChatResponse(
        public_scholarship=scholarship_guidance(turn, public_catalog()),
        expected_answer=expected(turn, turn.saved_revision),
        success=True, session_id=turn.session_id, language=request.language,
        response=turn.assistant_response, current_stage=turn.current_stage,
        is_mock=turn.processing_route not in {"groq_semantic_intent", "groq_hybrid"},
        processing_reason=turn.processing_reason, processing_model=turn.processing_model,
        processing_route=turn.processing_route, response_type=turn.response_type,
        clarification_required=turn.clarification_required, timestamp=datetime.now(timezone.utc),
    )


def _transcription_http_error(kind: str, language: str) -> tuple[int, str]:
    messages = {
        "en": {
            "empty": (400, "The audio upload is empty."),
            "invalid": (400, "The audio could not be decoded. Please record it again."),
            "unsupported": (415, "This file does not contain a supported audio track."),
            "too_long": (413, "The recording is longer than the 30-second limit."),
            "too_large": (413, "The audio file is larger than the 5 MB limit."),
            "model_unavailable": (503, "Local speech recognition is temporarily unavailable."),
            "transcription_failed": (500, "The audio could not be transcribed. Please try again."),
            "timeout": (504, "Speech transcription took too long. Please try again."),
        },
        "hi": {
            "empty": (400, "ऑडियो फ़ाइल खाली है।"),
            "invalid": (400, "ऑडियो पढ़ा नहीं जा सका। कृपया फिर से रिकॉर्ड करें।"),
            "unsupported": (415, "इस फ़ाइल में समर्थित ऑडियो ट्रैक नहीं है।"),
            "too_long": (413, "रिकॉर्डिंग 30 सेकंड की सीमा से लंबी है।"),
            "too_large": (413, "ऑडियो फ़ाइल 5 MB की सीमा से बड़ी है।"),
            "model_unavailable": (503, "स्थानीय वॉइस पहचान अभी उपलब्ध नहीं है।"),
            "transcription_failed": (500, "ऑडियो को टेक्स्ट में नहीं बदला जा सका। कृपया फिर कोशिश करें।"),
            "timeout": (504, "वॉइस प्रोसेसिंग में अधिक समय लगा। कृपया फिर कोशिश करें।"),
        },
        "hinglish": {
            "empty": (400, "Audio file khaali hai."),
            "invalid": (400, "Audio read nahi ho saka. Please dobara record karein."),
            "unsupported": (415, "Is file mein supported audio track nahi hai."),
            "too_long": (413, "Recording 30-second limit se lambi hai."),
            "too_large": (413, "Audio file 5 MB limit se badi hai."),
            "model_unavailable": (503, "Local speech recognition abhi available nahi hai."),
            "transcription_failed": (500, "Audio transcribe nahi ho saka. Please dobara try karein."),
            "timeout": (504, "Speech processing mein zyada waqt laga. Please dobara try karein."),
        },
        "auto": {
            "empty": (400, "The audio upload is empty."),
            "invalid": (400, "The audio could not be decoded. Please record it again."),
            "unsupported": (415, "This file does not contain a supported audio track."),
            "too_long": (413, "The recording is longer than the 30-second limit."),
            "too_large": (413, "The audio file is larger than the 5 MB limit."),
            "model_unavailable": (503, "Local speech recognition is temporarily unavailable."),
            "transcription_failed": (500, "The audio could not be transcribed. Please try again."),
            "timeout": (504, "Speech transcription took too long. Please try again."),
        },
    }
    return messages[language].get(kind, messages[language]["transcription_failed"])


@router.post(
    "/api/v1/transcribe",
    response_model=TranscriptionResponse,
    tags=["Speech"],
    summary="Transcribe a short audio recording locally",
    description=(
        "Accepts a decoded audio upload up to 5 MB and 30 seconds, then runs local speech recognition "
        "on CPU. This endpoint transcribes speech without translating it and does not call Groq. "
        "The model is loaded lazily on the first request."
    ),
    responses={
        400: {"description": "Empty or undecodable audio."},
        413: {"description": "Upload or decoded duration limit exceeded."},
        415: {"description": "No supported audio track was found."},
        422: {"description": "Missing upload or invalid language."},
        503: {"description": "Local speech model unavailable."},
        504: {"description": "Local transcription timed out."},
    },
)
async def transcribe(
    audio: UploadFile = File(..., description="Browser-recorded audio; decoder verifies the actual contents."),
    language: TranscriptionLanguage = Form("auto", description="Force hi or en. Hinglish uses the enabled local Hindi route or automatic detection."),
    retry_hindi: Annotated[bool, Form()] = False,
) -> TranscriptionResponse:
    try:
        if retry_hindi and language != "hi":
            raise HTTPException(422, "Hindi retry requires language hi.")
        payload = await audio.read(config.WHISPER_MAX_FILE_BYTES + 1)
        if len(payload) > config.WHISPER_MAX_FILE_BYTES:
            status_code, detail = _transcription_http_error("too_large", language)
            raise HTTPException(status_code=status_code, detail=detail)
        try:
            decoded = await run_in_threadpool(decode_audio, payload)
        except AudioValidationError as error:
            status_code, detail = _transcription_http_error(error.kind, language)
            raise HTTPException(status_code=status_code, detail=detail) from None

        try:
            result = await asyncio.wait_for(
                transcribe_audio(decoded, language, True) if retry_hindi else transcribe_audio(decoded, language),
                timeout=config.WHISPER_TIMEOUT_SECONDS,
            )
        except asyncio.TimeoutError:
            status_code, detail = _transcription_http_error("timeout", language)
            raise HTTPException(status_code=status_code, detail=detail) from None
        except TranscriptionServiceError as error:
            status_code, detail = _transcription_http_error(error.kind, language)
            raise HTTPException(status_code=status_code, detail=detail) from None

        return TranscriptionResponse(
            success=True,
            transcript=result.transcript,
            roman_transcript=roman_hindi(result.transcript),
            detected_language=result.detected_language,
            effective_language=result.effective_language,
            output_script=result.output_script,
            review_reasons=result.review_reasons,
            hindi_retry=result.hindi_retry,
            signal=decoded.signal,
            retained_seconds=result.retained_seconds,
            outcome=result.outcome,
            signal_warnings=result.signal_warnings,
            requested_language=language,
            audio_duration_seconds=result.audio_duration_seconds,
            processing_time_ms=result.processing_time_ms,
            speech_detected=result.speech_detected,
            model=result.model,
            requested_model=result.requested_model,
            hindi_retry_model=result.hindi_retry_model,
            initialization_ms=result.initialization_ms,
            fallback_reason=result.fallback_reason,
            language_probability=result.language_probability,
        )
    finally:
        await audio.close()
