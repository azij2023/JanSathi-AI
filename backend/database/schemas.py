"""Validated continuation data. Deliberately excludes history and generated text."""
from dataclasses import dataclass
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictBool, AwareDatetime

from backend.workflow.suggestions import Expected
from backend.knowledge.public_scholarships import Guidance
from backend.workflow.state import IncomeDraft, Language, Review, Session

WORKFLOW_VERSION = 1


class SavedUnavailable(Exception):
    """Uniform external outcome for nonexistent, expired and foreign records."""


class RevisionConflict(Exception):
    pass


class InvalidProgress(Exception):
    pass


class Consent(BaseModel):
    consent: StrictBool


class SessionInfo(BaseModel):
    session_id: UUID
    preferred_language: Language
    updated_at: AwareDatetime
    expires_at: AwareDatetime
    revision: int = Field(gt=0)


class SavedInfo(SessionInfo):
    expected_answer: Expected | None = None


class ResumeInfo(SavedInfo):
    public_scholarship: Guidance | None = None
    summary: str
    question: str
    reassessed: bool
    knowledge_unavailable: bool


@dataclass
class Saved:
    info: SessionInfo
    state: Session


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Context(Record):
    service_scope: Literal["public", "competition", "demo", "legacy"] = "legacy"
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
    support_confirmed: bool = False
    corrected_fields: list[str] = []
    question_attempts: int = Field(default=0, ge=0)
    turn_id: int = Field(ge=0)
    current_intent: str
    previous_intent: str
    confirmation_fields: list[str]
    pending_percentage: float | None = Field(default=None, ge=0, le=100)
    uncertain_facts: list[str]
    deferred_fields: list[str]
    conflicting_facts: dict[str, dict[str, str | int | float | bool | dict[str, str]]]


class Facts(Record):
    education_level: str | None = Field(default=None, max_length=80)
    education_stage: Literal["college", "university", "undergraduate", "postgraduate"] | None = None
    academic_year: Literal["first", "second", "third", "final"] | None = None
    semester: int | None = Field(default=None, ge=1, le=99)
    course: Literal["BSc", "MSc", "BTech", "MTech", "BA", "MA", "BCom", "MCom", "Bachelor", "Master", "Diploma"] | None = None
    age: int | None = Field(default=None, ge=1, le=120)
    cgpa: float | None = Field(default=None, ge=0, le=10)
    previous_class: str | None = Field(default=None, max_length=20)
    intended_education_level: str | None = Field(default=None, max_length=20)
    guardian_care: bool | None = None
    admission_context: Literal["previous","pending"] | None = None
    previous_exam_level: str | None = Field(default=None, max_length=80)
    marks_context: Literal["achieved", "previous", "reported", "unattributed"] | None = None
    completed_education_level: str | None = Field(default=None, max_length=80)
    student_status: str | None = Field(default=None, max_length=64)
    beneficiary: str | None = Field(default=None, max_length=48)
    academic_record_state: Literal["clear", "ambiguous"] | None = None
    income_amount: int | float | Decimal | None = None
    marks_percentage: int | float | Decimal | None = None
    income_period: Literal["monthly", "annual", "daily", "weekly"] | None = None
    income_owner: Literal["personal", "family", "other", "parent", "guardian"] | None = None
    income_approximate: bool | None = None
    conversion_confirmed: bool | None = None
