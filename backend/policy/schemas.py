from datetime import datetime, timezone
from decimal import Decimal
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Status(StrEnum):
    APPEARS_SATISFIED = "APPEARS_SATISFIED"
    APPEARS_UNSATISFIED = "APPEARS_UNSATISFIED"
    INFORMATION_MISSING = "INFORMATION_MISSING"
    CLARIFICATION_REQUIRED = "CLARIFICATION_REQUIRED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    HUMAN_REVIEW = "HUMAN_REVIEW"


class Truth(StrEnum):
    TRUE = "TRUE"
    FALSE = "FALSE"
    UNKNOWN = "UNKNOWN"


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EvidenceReference(Record):
    source_id: str
    document_id: str
    document_title: str
    page_number: int = Field(gt=0)
    section_id: str
    direct_for: str
    fictional: bool


class ConditionEvaluation(Record):
    truth: Truth
    reasons: list[str] = []
    missing_fields: list[str] = []
    conflicting_fields: list[str] = []
    children: list["ConditionEvaluation"] = []


class RuleEvaluation(ConditionEvaluation):
    rule_id: str
    field: str
    operator: str
    expected_value: Any
    unit: str | None = None
    normalized_value: Any = Field(default=None, repr=False)
    conversion: str | None = None
    difference: Decimal | None = None
    difference_unit: str | None = None
    compared_bound: Decimal | None = None


class ExceptionAssessment(Record):
    exception_id: str
    condition: dict
    evaluation: ConditionEvaluation
    effect: str
    alternative_document_ids: list[str] = []
    alternative_requirement_ids: list[str] = []
    affected_document_ids: list[str] = []
    affected_requirement_ids: list[str] = []
    evidence_references: list[EvidenceReference] = []


class RequirementAssessment(Record):
    requirement_id: str
    service_id: str
    field_name: str
    rule_ids: list[str]
    rules: list[RuleEvaluation]
    citizen_value: Any = Field(default=None, repr=False)
    normalized_value: Any = Field(default=None, repr=False)
    required_condition: dict | None = None
    applicable_when: dict | None = None
    applicability_status: Truth
    original_status: Status
    assessment_status: Status
    missing_fields: list[str]
    conflicting_fields: list[str]
    exception_ids: list[str]
    supporting_source_ids: list[str]
    evidence_references: list[EvidenceReference]
    explanation_code: str
    explanation_parameters: dict
    recommended_next_action: str
    knowledge_pack_id: str
    knowledge_version: str
    evaluation_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class EvaluationSummary(Record):
    total: int
    applicable: int
    counts: dict[Status, int]
    applicable_exceptions: list[str]
    supporting_source_ids: list[str]
    next_action: str


class ServiceAssessment(Record):
    service_id: str
    requirements: list[RequirementAssessment]
    exceptions: list[ExceptionAssessment]
    summary: EvaluationSummary
