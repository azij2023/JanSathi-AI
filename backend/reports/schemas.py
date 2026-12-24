from typing import Literal

from pydantic import AwareDatetime, Field

from backend.documents.schemas import DocumentReadinessSummary
from backend.intelligence.schemas import DocumentStatus
from backend.policy.schemas import Record, Status, Truth
from backend.workflow.state import Language, Value


class Metadata(Record):
    citizen_mode: Literal["competition", "public"] | None = None
    catalog_version: str | None = None
    report_id: str
    case_reference: str
    report_schema_version: Literal["1.0"] = "1.0"
    generated_at: AwareDatetime
    preferred_language: Language
    service_id: str | None = None
    service_name: str | None = None
    service_sources: list[str] = []
    knowledge_pack_id: str | None = None
    knowledge_version: str | None = None
    knowledge_mode: Literal["demo", "unavailable", "public"]
    fictional: bool
    warning: str | None
    source_session_revision: int = Field(ge=0)
    report_revision: int = Field(ge=0)
    assessment_status: Literal["not_assessed", "provisional", "assessed"] = "not_assessed"
    report_status: Literal["preparation", "mock", "referral"] = "preparation"


class Fact(Record):
    pending: bool = False
    corrected: bool = False
    field: str
    label: str
    value: Value | None
    status: Literal["confirmed", "self_reported", "approximate", "missing", "uncertain", "conflicting"]
    proposed: Value | None = None
    approximate: bool = False


class Evidence(Record):
    reference: str
    source_id: str
    document_title: str
    page_number: int = Field(gt=0)
    section_id: str
    original_text: str = Field(min_length=1)
    document_version: str
    language: str
    fictional: bool


class Linked(Record):
    sources: list[str]


class Action(Linked):
    code: str
    label: str
    document_id: str | None = None
    action_id: str | None = None
    field: str | None = None


class Requirement(Linked):
    requirement_id: str
    name: str
    field: str
    citizen_value: Value | None
    normalized_value: Value | None
    condition: str
    applicable_when: dict | None
    unit: str | None
    assessment_status: Status
    explanation: str
    exception_ids: list[str]


class ExceptionNote(Linked):
    exception_id: str
    explanation: str
    effect: str


class Observation(Record):
    name: str
    citizen_reported_status: DocumentStatus
    conflicting_status: DocumentStatus | None = None


class Alternative(Observation, Linked):
    document_id: str
    applicability_status: Truth
    human_review_required: bool


class Document(Alternative):
    obligation_id: str
    mandatory: bool
    fulfilment_status: str
    reason: str
    alternatives: list[Alternative]
    accepted_alternative_id: str | None
    exception_ids: list[str]
    recommended_action: Action | None


class MockApplication(Linked):
    heading: str
    warning: str
    service_name: str
    fields: dict[str, Value]
    availability: dict[str, DocumentStatus]
    pending_review: list[str]
    submitted: Literal[False] = False


class Referral(Linked):
    reasons: list[str]
    limitation: str
    destination: None = None


from backend.knowledge.public_scholarships import Guidance


class CaseFile(Record):
    public_scholarship: Guidance | None = None
    metadata: Metadata
    citizen_information: list[Fact]
    missing_information: list[str]
    conflicting_information: list[str]
    observations: list[Observation] = []
    requirements: list[Requirement] = []
    applicable_exceptions: list[ExceptionNote] = []
    checklist: list[Document] = []
    readiness: DocumentReadinessSummary | None = None
    primary_action: Action
    remaining_actions: list[Action] = []
    mock_application: MockApplication | None = None
    referral: Referral | None = None
    evidence: list[Evidence] = []
    limitation: str | None = None
    authority_disclaimer: str
    spoken_summary: str = ""
