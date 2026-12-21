from typing import Literal

from pydantic import Field, model_validator

from backend.intelligence.schemas import DocumentStatus
from backend.policy.schemas import EvidenceReference, ExceptionAssessment, Record, Status, Truth


class DocumentObservation(Record):
    document_id: str
    citizen_reported_status: DocumentStatus
    conflicting_status: DocumentStatus | None = None
    deferred: bool = False


class Citation(EvidenceReference):
    original_text: str
    document_version: str


class DocumentObligation(Record):
    service_id: str
    document_id: str
    document_name: dict[str, str]
    obligation_id: str
    associated_requirement_ids: list[str]
    mandatory: bool
    conditional: bool
    applicable_when: dict | None = None
    alternative_document_ids: list[str]
    knowledge_pack_version: str
    supporting_source_ids: list[str]
    evidence_references: list[Citation]


class DocumentApplicability(Record):
    applicability_status: Truth
    exception_ids: list[str] = []
    exceptions: list[ExceptionAssessment] = []
    requirement_statuses: dict[str, Status] = {}
    requirement_conditions: dict[str, dict | None] = {}
    requirement_applicability: dict[str, Truth] = {}
    missing_information: list[str] = []
    exempt: bool = False
    human_review_required: bool = False
    clarification_required: bool = False


class AlternativeAssessment(DocumentObservation):
    document_name: dict[str, str]
    applicability_status: Truth
    applicable_when: dict | None = None
    exception_ids: list[str] = []
    missing_information: list[str] = []
    evidence_references: list[Citation]
    human_review_required: bool = False


class RecommendedAction(Record):
    code: Literal["clarify", "review", "collect", "ask", "alternative", "missing",
                  "expired", "pending", "incomplete", "summary"]
    document_id: str | None = None
    field: str | None = None
    action_id: str | None = None
    supporting_source_ids: list[str] = []
    evidence_references: list[Citation] = []
    label: dict[str, str]


class DocumentAssessment(DocumentObligation, DocumentApplicability, DocumentObservation):
    fulfilment_status: Literal["SATISFIED_DIRECTLY", "SATISFIED_BY_ALTERNATIVE", "MISSING",
                              "EXPIRED", "PENDING", "UNKNOWN", "NOT_APPLICABLE", "EXEMPT",
                              "CLARIFICATION_REQUIRED", "HUMAN_REVIEW"]
    alternatives: list[AlternativeAssessment]
    accepted_alternative_id: str | None = None
    explanation_code: str
    explanation_parameters: dict
    recommended_next_action: RecommendedAction | None = None

    @property
    def applicable(self):
        return self.applicability_status == Truth.TRUE and not self.exempt


class Indicator(Record):
    numerator: int = Field(ge=0)
    denominator: int = Field(ge=0)
    unresolved: int = Field(ge=0)
    percentage: float | None = Field(ge=0, le=100)
    status: Literal["assessed", "provisional", "not_applicable", "not_assessed"]

    @model_validator(mode="after")
    def check_counts(self):
        if self.numerator > self.denominator:
            raise ValueError("Invalid counts")
        if (self.unresolved or not self.denominator) and self.percentage is not None:
            raise ValueError("Incomplete indicator")
        return self


class DocumentReadinessSummary(Record):
    information_completeness: Indicator
    document_readiness: Indicator
    evidence_coverage: Indicator
    document_status_completeness: Indicator
    mandatory_counts: dict[str, int]
    optional_count: int
    exempt_count: int
    review_count: int


class DocumentChecklist(Record):
    service_id: str
    knowledge_pack_id: str
    knowledge_pack_version: str
    fictional: bool
    basis: Literal["self_report"] = "self_report"
    items: list[DocumentAssessment]
    readiness: DocumentReadinessSummary
    primary_action: RecommendedAction
    remaining_actions: list[RecommendedAction]
