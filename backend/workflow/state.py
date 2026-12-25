"""Only Session fields cross the turn boundary."""
from decimal import Decimal
from typing import Literal, TypedDict
from uuid import UUID

from pydantic import BaseModel, Field
from backend.documents.schemas import DocumentChecklist
from backend.intelligence.schemas import DocumentStatus
from backend.intelligence.semantics import Percentage
from backend.policy.schemas import EvaluationSummary, RequirementAssessment, ServiceAssessment

Value = str | float | int | bool | Decimal
Language = Literal["en", "hi", "hinglish"]


class IncomeDraft(BaseModel):
    amount: float | None = Field(default=None, ge=0)
    owner: Literal["personal", "family"] | None = None
    period: Literal["annual", "monthly"] | None = None


class Review(BaseModel):
    beneficiary: Literal["son", "daughter"] | None = None
    education_level: Literal["Class 11", "Class 12"] | None = None
    previous_exam_level: Literal["Class 10", "Class 11"] | None = None
    marks_percentage: int | None = Field(default=None, ge=0, le=100)
    income_amount: int | None = Field(default=None, ge=0, lt=1000000000)
    income_period: Literal["monthly", "annual"] | None = None
    income_owner: Literal["personal", "family"] | None = None
    support: bool = False
    proof: Literal["missing", "available", "expired", "unknown"] | None = None
    discover: bool = False


class Session(BaseModel):
    session_id: UUID
    turn_id: int = Field(default=0, ge=0)
    preferred_language: Language = "en"
    current_stage: str = "start"
    previous_stage: str = ""
    current_intent: str = "unknown"
    previous_intent: str = ""
    selected_service_id: str | None = None
    candidate_service_ids: list[str] = []
    collected_facts: dict[str, Value] = {}
    confirmed_facts: set[str] = set()
    uncertain_facts: set[str] = set()
    conflicting_facts: dict[str, dict[str, Value]] = {}
    fact_provenance: dict[str, int] = {}
    correction_history: list[tuple[str, Value, Value, int]] = []
    required_fields: list[str] = []
    missing_fields: list[str] = []
    deferred_fields: set[str] = set()
    pending_question: str = ""
    pending_field: str = ""
    confirmation_fields: list[str] = []
    pending_percentage: float | None = Field(default=None, ge=0, le=100)
    document_ids: dict[str, str] = {}
    document_statuses: dict[str, DocumentStatus] = {}
    document_conflicts: dict[str, DocumentStatus] = {}
    document_checklist: DocumentChecklist | None = Field(default=None, repr=False)
    retrieved_source_ids: list[str] = []
    evidence_references: list[tuple[str, int, str]] = []
    knowledge_mode: str = ""
    knowledge_pack_version: str = ""
    knowledge_pack_id: str = ""
    completed_stages: set[str] = set()
    support_requested: bool = False
    public_discovery: bool = False
    public_route: Literal["", "fresh", "renewal"] = ""
    public_institution: Literal["", "wb", "other"] = ""
    public_switch: bool = False
    marks_stage: Literal["", "owner", "exam", "value"] = ""
    proposed_marks: float | None = Field(default=None, ge=0, le=100)
    public_review: bool = False
    public_version: str = Field(default="", max_length=80)
    public_inquiry: str = Field(default="", pattern=r"^(?:20\d{2}-\d{2}|ambiguous)?$")
    public_ends: dict[str, str] = {}
    public_validity: dict[str, Literal["future", "today", "expired", "valid", "not_expired"]] = {}
    review: Review | None = None
    income_draft: IncomeDraft | None = None
    certificate_stage: Literal["", "name", "income", "missing_income", "status"] = ""
    public_document: str = Field(default="", max_length=50)
    public_exception: bool = False
    public_domicile: Literal["", "west_bengal", "other"] = ""
    public_year: str = Field(default="", pattern=r"^(?:20\d{2}-\d{2})?$")
    public_board: Literal["", "listed", "other"] = ""
    corrected_fields: set[str] = set()
    interactive: bool = False
    explicit_path: str | None = None
    question_attempts: int = 0
    discovery_methods: list[str] = []
    workflow_status: str = "active"
    requirement_assessments: list[RequirementAssessment] = Field(default_factory=list, repr=False)
    policy_missing_fields: list[str] = []
    unresolved_requirements: list[str] = []
    applicable_exceptions: list[str] = []
    assessed_knowledge_version: str = ""
    assessment_status_summary: EvaluationSummary | None = None
    assessment_evidence_ids: list[str] = []

    def assessment_conflicts(self):
        blocked = set(self.conflicting_facts) | (self.uncertain_facts - self.deferred_fields)
        if self.interactive:
            # A reported score can be displayed while its meaning is confirmed.
            blocked |= ({"income_amount", "marks_percentage"} & self.collected_facts.keys()) - self.confirmed_facts
        return blocked

    def invalidate_assessments(self):
        self.document_checklist = None
        self.requirement_assessments = []
        self.policy_missing_fields = []
        self.unresolved_requirements = []
        self.applicable_exceptions = []
        self.assessed_knowledge_version = ""
        self.assessment_status_summary = None
        self.assessment_evidence_ids = []


class Turn(Session):
    # Transient, valid only between identification and assessment on this turn.
    matched_policy: ServiceAssessment | None = Field(default=None, exclude=True, repr=False)
    saved_revision: int | None = None
    current_message: str = Field(min_length=1, max_length=2000, repr=False)
    development: bool = False
    previous_question_field: str = ""
    clarification_required: bool = False
    clarification_reason: str = ""
    escalation_required: bool = False
    escalation_reason: str = ""
    processing_reason: str | None = None
    processing_model: str | None = None
    processing_route: str = "deterministic"
    response_type: str = "acknowledgement"
    assistant_response: str = ""
    changed: set[str] = set()
    nodes: list[str] = []
    decisions: list[str] = []
    methods: list[str] = []
    error: str = ""
    percentages: tuple[Percentage, ...] = Field(default=(), repr=False)
    operation: str = ""
    incoming: dict[str, Value] = {}
    documents: dict[str, DocumentStatus] = {}
    correction: bool = False
    duration_ms: float = 0

    def snapshot(self) -> Session:
        return Session.model_validate(self.model_dump(include=set(Session.model_fields)))

    def trace(self) -> dict:
        return dict(turn=self.turn_id, nodes=self.nodes, stages=[self.previous_stage, self.current_stage],
                    routes=self.decisions, changed=sorted(self.changed), methods=self.methods,
                    sources=self.retrieved_source_ids, ms=self.duration_ms, error=self.error)


class Flow(TypedDict):
    turn: Turn
