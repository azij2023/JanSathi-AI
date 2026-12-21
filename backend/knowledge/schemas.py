"""Validated, source-traceable knowledge-pack record schemas.

These models describe policy knowledge only. They deliberately do not contain
citizen/session state and do not execute any rules.
"""

from __future__ import annotations

from datetime import date
from math import isfinite
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, model_validator

KnowledgeMode = Literal["demo", "approved"]
ApprovalStatus = Literal["demo_only", "approved", "unapproved", "pending_review"]
DataType = Literal["numeric", "boolean", "categorical", "string", "date", "unknown"]
DocumentState = Literal["available", "missing", "expired", "pending", "unknown"]
RuleOperator = Literal["eq", "ne", "lt", "lte", "gt", "gte", "in", "between", "exists"]
ActionType = Literal[
    "collect_information",
    "obtain_document",
    "confirm_information",
    "prepare_mock_application",
    "request_human_review",
    "referral",
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=False)


class BilingualText(StrictModel):
    en: str = Field(min_length=1)
    hi: str = Field(min_length=1)


class ConditionExpression(StrictModel):
    """Declarative leaf or AND/OR expression; never evaluated in Step 10."""

    all: list[ConditionExpression] | None = None
    any: list[ConditionExpression] | None = None
    field: str | None = None
    operator: RuleOperator | None = None
    value: Any = None

    @model_validator(mode="after")
    def validate_shape(self) -> ConditionExpression:
        group_set = self.all is not None or self.any is not None
        leaf_set = self.field is not None or self.operator is not None
        if group_set and (leaf_set or self.value is not None):
            raise ValueError("A condition must be either a group or a leaf, not both.")
        if self.all is not None and (not self.all or self.any is not None):
            raise ValueError("Condition 'all' must be non-empty and cannot coexist with 'any'.")
        if self.any is not None and not self.any:
            raise ValueError("Condition 'any' must be non-empty.")
        if not group_set and (not self.field or not self.operator):
            raise ValueError("A leaf condition requires both field and operator.")
        if group_set:
            return self
        if self.operator != "exists" and self.value is None:
            raise ValueError("A comparison requires a non-null value.")
        if self.operator in {"lt", "lte", "gt", "gte", "between"}:
            bounds = self.value if self.operator == "between" else [self.value]
            if not isinstance(bounds, list) or any(
                type(item) is not int and not (type(item) is float and isfinite(item))
                for item in bounds
            ):
                raise ValueError("Numeric comparisons require finite numbers.")
        if self.operator == "between" and (
            not isinstance(self.value, list) or len(self.value) != 2
        ):
            raise ValueError("A between condition requires exactly two values.")
        if self.operator == "between" and self.value[0] > self.value[1]:
            raise ValueError("Condition lower bound exceeds upper bound.")
        if self.operator == "in" and (not isinstance(self.value, list) or not self.value):
            raise ValueError("An in condition requires a non-empty value list.")
        if self.operator == "exists" and self.value is not None and type(self.value) is not bool:
            raise ValueError("An exists condition accepts only a boolean or null value.")
        return self


class KnowledgeManifest(StrictModel):
    pack_id: str = Field(min_length=1)
    pack_name: str = Field(min_length=1)
    version: str = Field(min_length=1)
    description: str = Field(min_length=1)
    knowledge_mode: KnowledgeMode
    fictional: StrictBool
    approval_status: ApprovalStatus
    supported_languages: list[Literal["en", "hi", "hinglish"]] = Field(min_length=1)
    created_date: date
    effective_date: date | None = None
    source_documents: list[str] = Field(min_length=1)


class ServiceRecord(StrictModel):
    service_id: str = Field(min_length=1)
    service_name: BilingualText
    service_category: str = Field(min_length=1)
    description: BilingualText
    supported_intents: list[str] = Field(min_length=1)
    required_fact_ids: list[str] = Field(default_factory=list)
    requirement_ids: list[str] = Field(min_length=1)
    document_ids: list[str] = Field(default_factory=list)
    exception_ids: list[str] = Field(default_factory=list)
    action_ids: list[str] = Field(min_length=1)
    source_ids: list[str] = Field(min_length=1)
    active_status: Literal["active", "inactive", "draft"]


class RequirementRecord(StrictModel):
    rule_combination: Literal["all", "any"] | None = None
    requirement_id: str = Field(min_length=1)
    service_id: str = Field(min_length=1)
    field_name: str = Field(min_length=1)
    display_name: BilingualText
    description: BilingualText
    data_type: DataType
    mandatory: StrictBool
    condition: ConditionExpression | None = None
    applicable_when: ConditionExpression | None = None
    clarification_question: BilingualText
    source_ids: list[str] = Field(min_length=1)


class DocumentRecord(StrictModel):
    document_id: str = Field(min_length=1)
    document_name: BilingualText
    description: BilingualText
    aliases: dict[Literal["en", "hi", "hinglish"], list[str]]
    associated_requirement_ids: list[str] = Field(default_factory=list)
    mandatory: StrictBool
    applicable_when: ConditionExpression | None = None
    alternative_document_ids: list[str] = Field(default_factory=list)
    supported_citizen_states: list[DocumentState] = Field(
        default_factory=lambda: ["available", "missing", "expired", "pending", "unknown"],
        min_length=1,
    )
    source_ids: list[str] = Field(min_length=1)


class RuleRecord(StrictModel):
    rule_id: str = Field(min_length=1)
    service_id: str = Field(min_length=1)
    requirement_id: str = Field(min_length=1)
    field: str = Field(min_length=1)
    operator: RuleOperator
    expected_value: Any = None
    unit: str | None = None
    description: str = Field(min_length=1)
    source_ids: list[str] = Field(min_length=1)


class ExceptionRecord(StrictModel):
    effect: Literal["exempt", "review", "alternative_document", "alternative_requirement"] | None = None
    alternative_requirement_ids: list[str] | None = None
    exception_id: str = Field(min_length=1)
    service_id: str = Field(min_length=1)
    affected_requirement_ids: list[str] = Field(default_factory=list)
    affected_document_ids: list[str] = Field(default_factory=list)
    condition: ConditionExpression
    alternative_document_ids: list[str] = Field(default_factory=list)
    explanation: BilingualText
    source_ids: list[str] = Field(min_length=1)


class ActionRecord(StrictModel):
    action_id: str = Field(min_length=1)
    service_id: str = Field(min_length=1)
    action_type: ActionType
    applicable_when: ConditionExpression | None = None
    description: BilingualText
    next_step: BilingualText
    source_ids: list[str] = Field(min_length=1)


class SourceRecord(StrictModel):
    source_id: str = Field(min_length=1)
    document_id: str = Field(min_length=1)
    document_title: str = Field(min_length=1)
    document_version: str = Field(min_length=1)
    page_number: StrictInt = Field(ge=1)
    section_id: str = Field(min_length=1)
    section_title: str = Field(min_length=1)
    original_text: str = Field(min_length=1)
    language: Literal["en", "hi"]
    fictional: StrictBool
    approval_status: ApprovalStatus


class KnowledgePack(StrictModel):
    manifest: KnowledgeManifest
    services: list[ServiceRecord] = Field(min_length=1)
    requirements: list[RequirementRecord] = Field(min_length=1)
    documents: list[DocumentRecord] = Field(min_length=1)
    rules: list[RuleRecord] = Field(min_length=1)
    exceptions: list[ExceptionRecord] = Field(min_length=1)
    actions: list[ActionRecord] = Field(min_length=1)
    sources: list[SourceRecord] = Field(min_length=1)


class ExtractedPDFPage(StrictModel):
    page_number: StrictInt = Field(ge=1)
    original_text: str
    empty: bool
    has_images: bool
    requires_ocr: bool


class ExtractedPDF(StrictModel):
    document_title: str
    document_version: str | None
    metadata: dict[str, str]
    pages: list[ExtractedPDFPage]
    fictional: StrictBool
    approval_status: Literal["unapproved"] = "unapproved"
