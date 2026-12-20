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
IncomePeriod = Literal["monthly", "annual"]
IncomeOwner = Literal["personal", "family", "other"]


class StructuredReply(BaseModel):
    """Every property is required; nullable scalars represent unknown facts."""

    model_config = ConfigDict(extra="forbid")

    intent: Intent
    detected_language: DetectedLanguage
    requested_service: str | None
    beneficiary: str | None
    education_level: str | None
    completed_education_level: str | None
    marks_percentage: float | None
    income_amount: float | None
    income_period: IncomePeriod | None
    income_owner: IncomeOwner | None
    income_approximate: bool | None
    available_documents: list[str]
    missing_documents: list[str]
    correction_detected: bool
    corrected_field: str | None
    previous_value: str | None
    corrected_value: str | None
    clarification_required: bool
    clarification_question: str | None
    citizen_response: str = Field(description="Short user-facing answer in the selected language.")


def strict_json_schema() -> dict[str, object]:
    """Return a strict JSON Schema compatible with Groq structured outputs."""

    schema = StructuredReply.model_json_schema()
    schema["additionalProperties"] = False
    properties = schema.get("properties", {})
    if isinstance(properties, dict):
        schema["required"] = list(properties)
    return schema
