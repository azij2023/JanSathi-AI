"""Pydantic request and response models for the public API."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

LanguageId = Literal["hi", "en", "hinglish"]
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
    speech_processing_status: Literal["not_operational"]
    description: str


class ChatRequest(BaseModel):
    model_config = ConfigDict(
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

    message: ChatMessage = Field(
        description="Text accepted for temporary mock interaction; it is not echoed or stored. Max 2000 characters."
    )
    language: LanguageId = Field(description="Supported internal language identifier: hi, en, or hinglish.")
    session_id: UUID | None = Field(default=None, description="Optional session UUID; generated if omitted.")

    @field_validator("message")
    @classmethod
    def reject_whitespace_only(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Message must contain non-whitespace characters.")
        return value


class ChatResponse(BaseModel):
    success: Literal[True]
    session_id: UUID
    language: LanguageId
    response: str
    current_stage: Literal["mock"]
    is_mock: Literal[True]
    timestamp: datetime
