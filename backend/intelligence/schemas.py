"""Validated, provider-neutral structured output contract for citizen chat."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Intent = Literal[
    "greeting",
    "service_inquiry",
    "education_financial_assistance",
    "document_inquiry",
    "provide_information",
    "correct_information",
    "clarification",
    "official_approval_request",
    "unsupported_request",
    "unknown",
]
DetectedLanguage = Literal["hi", "en", "hinglish"]
IncomePeriod = Literal["monthly", "annual", "daily", "weekly"]
IncomeOwner = Literal["personal", "family", "other", "parent", "guardian"]
DocumentStatus = Literal["available", "missing", "expired", "pending", "unknown"]


class StructuredReply(BaseModel):
    """Comprehensive internal contract; this full model is not sent to Groq."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent
    detected_language: DetectedLanguage
    requested_service: str | None
    beneficiary: str | None
    education_level: str | None
    education_stage: Literal["college", "university", "undergraduate", "postgraduate"] | None = None
    academic_year: Literal["first", "second", "third", "final"] | None = None
    semester: int | None = Field(default=None, ge=1, le=99)
    course: Literal["BSc", "MSc", "BTech", "MTech", "BA", "MA", "BCom", "MCom", "Bachelor", "Master", "Diploma"] | None = None
    age: int | None = Field(default=None, ge=1, le=120)
    cgpa: float | None = Field(default=None, ge=0, le=10)
    previous_class: str | None = Field(default=None, max_length=20)
    intended_education_level: str | None = Field(default=None, max_length=20)
    previous_exam_level: str | None = Field(default=None, max_length=80)
    student_status: str | None = None
    completed_education_level: str | None
    marks_percentage: float | None
    income_amount: float | None
    income_period: IncomePeriod | None
    income_owner: IncomeOwner | None
    income_approximate: bool | None
    available_documents: list[str]
    missing_documents: list[str]
    document_states: dict[str, DocumentStatus] = Field(default_factory=dict)
    correction_detected: bool
    corrected_field: str | None
    previous_value: str | None
    corrected_value: str | None
    clarification_required: bool
    clarification_question: str | None
    citizen_response: str = Field(description="Short user-facing answer in the selected language.")


class ProviderSemanticReply(BaseModel):
    """Compact semantic-only schema sent to the provider."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent


def _closed_required_schema(model: type[BaseModel]) -> dict[str, object]:
    schema = model.model_json_schema()
    schema["additionalProperties"] = False
    properties = schema.get("properties", {})
    if isinstance(properties, dict):
        schema["required"] = list(properties)
    return schema


def strict_json_schema() -> dict[str, object]:
    """Return the compact strict provider schema, not the full internal model."""

    return _closed_required_schema(ProviderSemanticReply)


def internal_structured_schema() -> dict[str, object]:
    """Return the comprehensive schema used only for internal contract metrics."""

    return _closed_required_schema(StructuredReply)
