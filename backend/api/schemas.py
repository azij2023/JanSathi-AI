"""Pydantic request and response models for the public API."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

from backend.voice.audio_validation import Signal
from backend.workflow.suggestions import Selection, Expected
from backend.voice.quality import Issue, Script, Outcome

LanguageId = Literal["hi", "en", "hinglish"]
TranscriptionLanguage = Literal["hi", "en", "hinglish", "auto"]
ChatMessage = Annotated[str, StringConstraints(min_length=1, max_length=2000)]


class RootResponse(BaseModel):
    application_name: str
    version: str
    status: Literal["running"]
    documentation_url: str


class HealthResponse(BaseModel):
    status: Literal["healthy"]
    version: str
    timestamp: datetime


class LanguageOption(BaseModel):
    id: LanguageId
    display_name: str
    browser_speech_locale: str | None = Field(
        description="Browser speech locale when applicable; Hinglish has no standard locale."
    )
    note: str | None = None


class LanguagesResponse(BaseModel):
    languages: list[LanguageOption]
    speech_processing_status: Literal["local_transcription_available"]
    description: str


class VoiceApproval(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: ChatMessage
    synthetic_only: bool = Field(strict=True)
    language: LanguageId
    session_id: UUID | None = None
    revision: int | None = Field(default=None, ge=1, strict=True)


class ChatRequest(BaseModel):
    approval: str | None = Field(default=None, min_length=40, max_length=64)
    synthetic_consent: bool = Field(default=False, strict=True)
    local_only: bool = Field(default=False, strict=True)
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "message": "मुझे scholarship के बारे में जानना है",
                    "language": "hi",
                    "session_id": None,
                }
            ]
        }
    )

    revision: int | None = Field(default=None, ge=1, strict=True)
    selection: Selection | None = None
    message: ChatMessage = Field(
        description="Turn text. Structured facts are retained temporarily, not a transcript. Max 2000 characters."
    )
    language: LanguageId = Field(description="Supported internal language identifier: hi, en, or hinglish.")
    session_id: UUID | None = Field(default=None, description="Optional session UUID; generated if omitted.")

    @model_validator(mode="before")
    @classmethod
    def discard_legacy_preview_flags(cls, data):
        # Old clients included these ignored preview hints. Never forward them to a workflow.
        if isinstance(data, dict) and isinstance(data.get("development"), bool):
            return {key: value for key, value in data.items() if key not in {"development", "service_id"}}
        return data

    @field_validator("message")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message must contain non-whitespace characters.")
        return value


from backend.knowledge.public_scholarships import Guidance


class ChatResponse(BaseModel):
    public_scholarship: Guidance | None = None
    expected_answer: Expected | None = None
    success: Literal[True]
    session_id: UUID
    language: LanguageId
    response: str
    current_stage: str
    clarification_required: bool = False
    response_type: str = "acknowledgement"
    processing_reason: str | None = None
    processing_model: str | None = None
    processing_route: str = "deterministic"
    is_mock: bool
    timestamp: datetime


class TranscriptionResponse(BaseModel):
    success: Literal[True]
    transcript: str
    roman_transcript: str | None = None
    detected_language: str | None
    requested_language: TranscriptionLanguage
    effective_language: str | None
    task: Literal["transcribe"] = "transcribe"
    output_script: Script
    review_reasons: tuple[Issue, ...]
    hindi_retry: bool
    signal: Signal | None
    retained_seconds: float | None
    outcome: Outcome
    signal_warnings: tuple[Issue, ...]
    audio_duration_seconds: float = Field(ge=0)
    processing_time_ms: int = Field(ge=0)
    speech_detected: bool
    model: str
    requested_model: str | None = None
    hindi_retry_model: str | None = None
    initialization_ms: int | None = None
    fallback_reason: str | None = None
    language_probability: float | None = Field(
        default=None,
        ge=0,
        le=1,
        description="Whisper language-identification probability, not transcription accuracy.",
    )
