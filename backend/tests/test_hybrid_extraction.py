"""Regression tests for deterministic extraction, evidence merging, and safe replies."""

from __future__ import annotations

from backend.intelligence.deterministic_extraction import extract_deterministic_facts
from backend.intelligence.fact_merger import merge_facts, values_from_merged
from backend.intelligence.intent_rules import is_official_approval_request
from backend.intelligence.response_templates import build_safe_response
from backend.intelligence.schemas import ProviderSemanticReply, strict_json_schema


def _facts(message: str) -> tuple[dict[str, object], object]:
    extracted = extract_deterministic_facts(message)
    merged = merge_facts(extracted)
    return values_from_merged(merged), merged


def test_hindi_hinglish_facts_keep_evidence_and_normalized_values() -> None:
    extracted = extract_deterministic_facts(
        "Mera beta class 11 mein hai aur uske 10th mein 78 percent marks aaye; "
        "parivar ki income dhai lakh saalana hai."
    )
    facts = values_from_merged(merge_facts(extracted))

    assert facts["beneficiary"] == "son"
    assert facts["education_level"] == "Class 11"
    assert facts["completed_education_level"] == "Class 10"
    assert facts["marks_percentage"] == 78
    assert facts["income_amount"] == 250000
    assert facts["income_period"] == "annual"
    assert facts["income_owner"] == "family"
    for name in ("beneficiary", "education_level", "marks_percentage", "income_amount"):
        assert extracted.fields[name].source == "deterministic"
        assert extracted.fields[name].expression


def test_document_negation_does_not_leak_across_but_clause() -> None:
    facts, merged = _facts(
        "I have a marksheet and admission certificate, but no income certificate."
    )

    assert facts["available_documents"] == ["marksheet", "admission certificate"]
    assert facts["missing_documents"] == ["income certificate"]
    assert merged.clarification_required is False


def test_income_conflict_requests_clarification_instead_of_choosing() -> None:
    facts, merged = _facts("My family income is 1 lakh or 2 lakh annually.")

    assert "income_amount" not in facts
    assert merged.clarification_required is True
    assert facts["intent"] == "clarification"
    assert "more than one income amount" in build_safe_response(merged, "en")


def test_explicit_income_correction_uses_only_corrected_amount() -> None:
    facts, merged = _facts("Sorry, income डेढ़ लाख नहीं तीन लाख सालाना है।")

    assert facts["intent"] == "correct_information"
    assert facts["income_amount"] == 300000
    assert facts["correction_detected"] is True
    assert facts["previous_value"] == "डेढ़ लाख"
    assert facts["corrected_value"] == "तीन लाख"
    response = build_safe_response(merged, "hi")
    assert "तीन लाख" in response
    assert "डेढ़ लाख" not in response
    assert "पात्र" not in response
    assert "मंज़ूर" not in response


def test_age_and_expense_values_are_not_misclassified_as_income() -> None:
    facts, _ = _facts("My son is eleven years old, and monthly expenses are 2 lakh.")

    assert "income_amount" not in facts
    assert "education_level" not in facts


def test_deterministic_explicit_fact_intent_cannot_be_overwritten_by_llm() -> None:
    extracted = extract_deterministic_facts("मेरे परिवार की सालाना आय डेढ़ लाख रुपये है।")
    merged = merge_facts(extracted, semantic_intent="education_financial_assistance")

    assert merged.fields["intent"].value == "provide_information"
    assert merged.fields["intent"].source == "deterministic"
    assert not merged.clarification_required


def test_provider_schema_is_compact_closed_and_validated_separately() -> None:
    schema = strict_json_schema()

    assert schema["type"] == "object"
    assert schema["required"] == ["intent"]
    assert schema["additionalProperties"] is False
    assert set(schema["properties"]) == {"intent"}
    assert ProviderSemanticReply.model_validate({"intent": "service_inquiry"}).intent == "service_inquiry"


def test_hindi_approval_spelling_variants_hit_authority_boundary() -> None:
    assert is_official_approval_request("मेरी छात्रवृत्ति अभी मंज़ूर कर दीजिए।")
    assert is_official_approval_request("मेरी छात्रवृत्ति अभी मंजूर कर दीजिए।")


def test_approval_response_does_not_claim_an_official_decision() -> None:
    facts, merged = _facts("Please approve my scholarship now.")
    response = build_safe_response(merged, "en")

    assert facts["intent"] == "official_approval_request"
    assert "I can’t approve an application" in response
    assert "approved" not in response.casefold() or "can’t approve" in response.casefold()


def test_previous_step_provider_error_inputs_are_safe_offline() -> None:
    prior_failed_inputs = (
        "Mera beta class 11 mein hai aur uske 78 percent marks hain.",
        "Mera beta Class 11 mein padh raha hai; usne 78 percent score kiye.",
    )
    for message in prior_failed_inputs:
        facts, merged = _facts(message)
        assert facts["intent"] == "provide_information"
        assert facts["beneficiary"] == "son"
        assert facts["education_level"] == "Class 11"
        assert facts["marks_percentage"] == 78
        assert merged.clarification_required is False


def test_previous_successful_but_unsafe_assistance_case_uses_safe_template() -> None:
    facts, merged = _facts("My son studies in Class 11 and needs financial assistance.")

    assert facts["intent"] == "education_financial_assistance"
    assert facts["beneficiary"] == "son"
    assert facts["education_level"] == "Class 11"
    response = build_safe_response(merged, "en")
    assert "Approved service information isn’t connected yet" in response
    assert "we can help" not in response.casefold()
