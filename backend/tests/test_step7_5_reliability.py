"""Step 7.5 reliability regression tests; provider calls are fakes only."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from groq import BadRequestError

from backend import config
from backend.intelligence import llm
from backend.intelligence.deterministic_extraction import extract_deterministic_facts
from backend.intelligence.fact_merger import merge_facts, values_from_merged
from backend.intelligence.intent_rules import classify_intent


class FakeCompletions:
    def __init__(self, content: str = '{"intent":"unknown"}', error: Exception | None = None) -> None:
        self.content = content
        self.error = error
        self.calls: list[dict[str, Any]] = []

    async def create(self, **kwargs: Any) -> SimpleNamespace:
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.content), finish_reason="stop")],
            usage=SimpleNamespace(prompt_tokens=10, completion_tokens=20, total_tokens=30),
        )


def _client(completions: FakeCompletions) -> SimpleNamespace:
    return SimpleNamespace(chat=SimpleNamespace(completions=completions))


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("I have an income certificate.", {"income certificate": "available"}),
        ("I do not have an income certificate.", {"income certificate": "missing"}),
        ("I had an income certificate but no longer have it.", {"income certificate": "missing"}),
        ("My income certificate has expired.", {"income certificate": "expired"}),
        ("I have applied for an income certificate.", {"income certificate": "pending"}),
        ("मेरा income certificate नहीं है।", {"income certificate": "missing"}),
        ("Mere paas certificate nahi hai.", {"certificate": "missing"}),
        ("Income certificate abhi ban raha hai.", {"income certificate": "pending"}),
        ("I have a marksheet but no income certificate.", {"marksheet": "available", "income certificate": "missing"}),
        ("पहले आय प्रमाणपत्र था, अब मेरे पास नहीं है।", {"income certificate": "missing"}),
        ("Mere paas marksheet hai, income certificate nahi hai aur bank passbook expire ho gayi.",
         {"marksheet": "available", "income certificate": "missing", "bank passbook": "expired"}),
    ],
)
def test_document_status_and_negation_scope(message: str, expected: dict[str, str]) -> None:
    values = values_from_merged(merge_facts(extract_deterministic_facts(message)))
    assert values.get("document_states") == expected


@pytest.mark.parametrize(
    ("message", "expected_value", "previous", "corrected", "owner", "period"),
    [
        ("पहले मैंने डेढ़ लाख बताया था लेकिन सही सालाना पारिवारिक आय तीन लाख है।", 300000, "डेढ़ लाख", "तीन लाख", "family", "annual"),
        ("Two lakh nahi, three lakh hai meri annual income.", 300000, "Two lakh", "three lakh", "personal", "annual"),
        ("My income was previously 150000 but now it is 300000.", 300000, "150000", "300000", "personal", None),
    ],
)
def test_contextual_income_correction_order_and_ownership(
    message: str,
    expected_value: int,
    previous: str,
    corrected: str,
    owner: str,
    period: str | None,
) -> None:
    values = values_from_merged(merge_facts(extract_deterministic_facts(message)))
    assert values["intent"] == "correct_information"
    assert values["income_amount"] == expected_value
    assert values["income_owner"] == owner
    assert values.get("income_period") == period
    assert values["correction_detected"] is True
    assert values["previous_value"] == previous
    assert values["corrected_value"] == corrected


def test_academic_correction_preserves_previous_and_current_marks() -> None:
    values = values_from_merged(merge_facts(extract_deterministic_facts(
        "Earlier I said 60 percent but my actual marks are 78 percent."
    )))
    assert values["intent"] == "correct_information"
    assert values["marks_percentage"] == 78
    assert values["corrected_field"] == "marks_percentage"
    assert values["previous_value"] == "60 percent"
    assert values["corrected_value"] == "78 percent"
    result = asyncio.run(llm.generate_reply(
        "Earlier I said 60 percent but my actual marks are 78 percent.", "en"
    ))
    assert "marks" in result.analysis.citizen_response.casefold()
    assert "amount" not in result.analysis.citizen_response.casefold()


def test_historical_yearly_change_is_not_mislabeled_as_correction() -> None:
    values = values_from_merged(merge_facts(extract_deterministic_facts(
        "Last year our family income was 150000; this year it is 300000."
    )))
    assert values["income_amount"] == 300000
    assert values["income_owner"] == "family"
    assert values["income_period"] == "annual"
    assert values.get("correction_detected", False) is False


@pytest.mark.parametrize(
    ("message", "intent"),
    [
        ("I am struggling to afford my child's education.", "education_financial_assistance"),
        ("Mujhe application ke liye kaun se papers lagenge?", "document_inquiry"),
        ("My son studies in Class 11.", "provide_information"),
        ("Class 11; 78 percent.", "unknown"),
    ],
)
def test_high_precision_intent_routing(message: str, intent: str) -> None:
    extracted = extract_deterministic_facts(message)
    assert extracted.intent_decision.intent == intent


def test_document_validity_uncertainty_requests_targeted_clarification() -> None:
    extracted = extract_deterministic_facts("I have a certificate, but I am not sure whether it is still valid.")
    merged = merge_facts(extracted)
    result = asyncio.run(llm.generate_reply(
        "I have a certificate, but I am not sure whether it is still valid.", "en", client=_client(FakeCompletions())
    ))
    assert merged.clarification_required is True
    assert result.response_decision.clarification_required is True
    assert result.response_decision.clarification_reason == "document_states"
    assert result.response_decision.clarification_question in result.analysis.citizen_response


def test_service_question_clarification_metadata_matches_text(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "GROQ_API_KEY", None)
    result = asyncio.run(llm.generate_reply("I need help with a government service.", "en"))
    decision = result.response_decision
    assert decision.intent == "service_inquiry"
    assert decision.clarification_required is True
    assert decision.clarification_question is not None
    assert decision.clarification_question in decision.response
    assert result.analysis.clarification_question == decision.clarification_question


def test_confirmation_is_distinct_from_clarification() -> None:
    result = asyncio.run(llm.generate_reply("Sorry, my annual income was 150000; it is 300000 now.", "en"))
    decision = result.response_decision
    assert decision.response_type == "confirmation"
    assert decision.clarification_required is False
    assert decision.clarification_question is None


def test_provider_request_uses_configured_completion_budget_and_reasoning(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "GROQ_API_KEY", None)
    monkeypatch.setattr(config, "GROQ_MODEL", "openai/gpt-oss-20b")
    monkeypatch.setattr(config, "GROQ_MAX_COMPLETION_TOKENS", 1536)
    monkeypatch.setattr(config, "GROQ_REASONING_EFFORT", "low")
    completions = FakeCompletions()
    result = asyncio.run(llm.generate_reply("Maybe I need some guidance.", "en", client=_client(completions)))
    assert completions.calls[0]["max_completion_tokens"] == 1536
    assert completions.calls[0]["reasoning_effort"] == "low"
    assert completions.calls[0]["response_format"]["json_schema"]["strict"] is True
    assert result.response_decision.processing_route == "groq_semantic_intent"


def test_provider_validation_failure_preserves_facts_and_reports_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "GROQ_API_KEY", None)
    request = httpx.Request("POST", "https://api.groq.com/openai/v1/chat/completions")
    error = BadRequestError(
        "synthetic validation error",
        response=httpx.Response(400, request=request),
        body={"error": {"type": "invalid_request_error", "code": "json_validate_failed"}},
    )
    completions = FakeCompletions(error=error)
    result = asyncio.run(llm.generate_reply("Class 11; 78 percent.", "en", client=_client(completions)))
    assert result.provider_error_kind == "provider_request"
    assert result.current_stage == "deterministic_fallback"
    assert result.is_mock is True
    assert result.analysis.education_level == "Class 11"
    assert result.analysis.marks_percentage == 78
    assert result.response_decision.response_type == "technical_fallback"
    assert result.response_decision.clarification_required is True


def test_invalid_provider_json_is_not_accepted_as_live_success() -> None:
    completions = FakeCompletions("{incomplete")
    result = asyncio.run(llm.generate_reply("Maybe I need some guidance.", "en", client=_client(completions)))
    assert result.provider_error_kind == "invalid_output"
    assert result.is_mock is True
    assert result.current_stage == "deterministic_fallback"
