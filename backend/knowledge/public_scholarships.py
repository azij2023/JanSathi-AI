"""Reviewed, bounded public scholarship catalog. No network activity at runtime."""
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator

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
    closing_date: None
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


class Guidance(BaseModel):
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


@lru_cache(maxsize=1)
def load():
    return Pack.model_validate_json(Path(__file__).with_suffix(".json").read_bytes())


def enabled():
    return config.CITIZEN_SERVICE_MODE == "public"


def available():
    if enabled():
        try:
            return load()
        except (OSError, ValidationError):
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
