"""Reviewed, bounded public scholarship catalog. No network activity at runtime."""
from datetime import date
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from backend.documents.schemas import DocumentObservation
from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend import config
from backend.policy.operators import evaluate_operator
from backend.policy.schemas import Truth


class Pack(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    version: str
    review_status: Literal["reviewed_official_public"]
    academic_year: str = Field(pattern=r"^\d{4}-\d{2}$")
    scheme: str
    authority: str
    jurisdiction: Literal["West Bengal"]
    scope: str
    status: Literal["status_unverified"]
    published_opening: date
    closing_date: date | None
    institution_deadline: None
    sections: dict[str, str]
    retrieved_on: date
    marks_minimum: int = Field(ge=0, le=100)
    family_income_ceiling: int = Field(ge=0)
    monthly_rate: int = Field(gt=0)
    sources: dict[str, str]

    @field_validator("sources")
    @classmethod
    def official_sources(cls, values):
        if set(values) != {"guidelines", "application", "portal", "help", "faq", "national_referral"}:
            raise ValueError("Incomplete source inventory")
        for key, value in values.items():
            url = urlsplit(value)
            host = "scholarships.gov.in" if key == "national_referral" else "svmcm.wb.gov.in"
            if url.scheme != "https" or url.netloc != host or url.query or url.fragment:
                raise ValueError("Unapproved source URL")
        return values


class Condition(BaseModel):
    field: Literal["marks", "income"]
    value: float | None
    operator: Literal["gte", "lte"]
    threshold: int
    result: Truth
    source: Literal["guidelines"] = "guidelines"
    display: str


class Item(DocumentObservation):
    validity: str = ""
    label: str
    conditional: bool
    source: Literal["application"] = "application"
    display: str


class Guidance(BaseModel):
    model_config = ConfigDict(extra="forbid")
    mode: Literal["public"] = "public"
    catalog_id: Literal["wb-svmcm-hs"] = "wb-svmcm-hs"
    reviewed_on: date
    requested_year: str
    route: Literal["fresh", "renewal", "unknown"]
    jurisdiction: str
    board: str
    institution: str
    window: Literal["status_unverified"]
    historical_student_close: date | None
    institution_deadline: None
    sections: dict[str, str]
    conditions: list[Condition]
    items: list[Item]
    missing_fields: list[str]
    applicable: bool
    source_changed: bool
    spoken: str

    scheme: str
    authority: str
    year: str
    version: str
    status: str
    comparisons: list[str]
    checks: list[str]
    documents: list[str]
    next_action: str
    links: dict[str, str]

    def __getitem__(self, name):
        # The original offline evaluator reads the legacy mapping projection.
        if name not in type(self).model_fields:
            raise KeyError(name)
        return getattr(self, name)


def load():
    # Read on each projection. Fail closed on edits made without a new source review.
    import hashlib
    raw = Path(__file__).with_suffix(".json").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != "5cebdaf3eaaa8f9117c1b50b96a4fd69bd04e304ef150d8fbe2b1b27da5b9be6":
        raise ValueError("Public release has not been reviewed")
    pack = Pack.model_validate_json(raw)
    if (set(pack.sections) != set(pack.sources) or pack.academic_year != "2025-26"
            or not pack.version.startswith("svmcm-hs-2025-26.")
            or (pack.closing_date and not pack.published_opening < pack.closing_date <= pack.retrieved_on)):
        raise ValueError("Unreviewed cycle or inconsistent schedule")
    return pack


def enabled():
    return config.CITIZEN_SERVICE_MODE == "public"


def available():
    if enabled():
        try:
            return load()
        except (OSError, ValueError):
            return None
    return None


def requirements(state, pack):
    facts = state.collected_facts
    blocked = set(state.conflicting_facts) | state.uncertain_facts

    def reliable(key):
        return facts.get(key) if key not in blocked else None

    marks = reliable("marks_percentage") if reliable("previous_exam_level") == "Class 10" else None
    income = (reliable("income_amount") if reliable("income_owner") == "family"
              and reliable("income_period") == "annual" and not facts.get("income_approximate") else None)
    return [
        ("marks", marks, "gte", pack.marks_minimum,
         evaluate_operator("gte", marks, pack.marks_minimum, data_type="numeric").truth),
        ("income", income, "lte", pack.family_income_ceiling,
         evaluate_operator("lte", income, pack.family_income_ceiling, data_type="numeric").truth),
    ]


def compatible(state):
    level = state.collected_facts.get("education_level")
    return (state.public_domicile != "other" and level in (None, "Class 11", "Class 12")
            and not state.collected_facts.get("education_stage")
            and not state.collected_facts.get("course"))


if __name__ == "__main__":
    print(load().version)
