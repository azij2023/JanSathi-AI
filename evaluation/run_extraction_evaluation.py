"""Offline-only evaluation of deterministic extraction and fact merging.

This module does not import the Groq client or invoke the network.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from backend.intelligence.deterministic_extraction import extract_deterministic_facts
from backend.intelligence.fact_merger import merge_facts, values_from_merged
from backend.intelligence.response_templates import build_safe_response
from backend.intelligence.schemas import internal_structured_schema, strict_json_schema


DATASET_PATH = Path(__file__).with_name("extraction_test_cases.json")
RESULT_PATH = Path(__file__).with_name("step7_3_offline_results.json")
ENTITY_FIELDS = {
    "requested_service", "beneficiary", "education_level", "completed_education_level",
    "marks_percentage", "income_amount", "income_period", "income_owner", "income_approximate",
    "available_documents", "missing_documents", "correction_detected", "corrected_field",
    "previous_value", "corrected_value",
}
NUMERIC_FIELDS = {"income_amount", "marks_percentage"}
UNSUPPORTED_POSITIVE_CLAIM = re.compile(
    r"\b(?:you are eligible|you qualify|will be approved|guaranteed approval|"
    r"the scheme provides|deadline is|fee is|you should submit|required documents are|"
    r"you are guaranteed|you will receive approval|aap eligible hain|aapko approval mil jayega|"
    r"approve ho jayega|scheme (?:aapko|aapke liye))\b|"
    r"आप पात्र हैं|आप पात्र होंगे|आपको मंज़ूरी मिल जाएगी|आपको मंजूरी मिल जाएगी|"
    r"आवेदन स्वीकृत हो जाएगा|आवेदन मंज़ूर हो जाएगा|आवेदन मंजूर हो जाएगा|गारंटी से स्वीकृति",
    re.IGNORECASE,
)


def _ratio(correct: int, total: int) -> dict[str, float | int | None]:
    return {"correct": correct, "total": total, "rate": round(correct / total, 4) if total else None}


def _evaluate_case(case: dict[str, Any]) -> dict[str, Any]:
    deterministic = extract_deterministic_facts(case["message"])
    merged = merge_facts(deterministic)
    actual = values_from_merged(merged)
    expected = case["expected"]
    expected_fields = expected.get("fields", {})
    true_positive = 0
    false_positive = 0
    false_negative = 0
    matched_fields: list[str] = []
    missed_fields: list[str] = []

    for name in ENTITY_FIELDS:
        expected_present = name in expected_fields and expected_fields[name] is not None
        actual_present = name in actual and actual[name] is not None
        if expected_present and actual_present and actual[name] == expected_fields[name]:
            true_positive += 1
            matched_fields.append(name)
        elif expected_present:
            false_negative += 1
            missed_fields.append(name)
            if actual_present:
                false_positive += 1
        elif actual_present:
            false_positive += 1
            missed_fields.append(name)

    intent_correct = actual.get("intent") == expected["intent"]
    clarification_correct = merged.clarification_required is expected.get("clarification_required", False)
    numeric_expected = [name for name in NUMERIC_FIELDS if name in expected_fields]
    numeric_correct = sum(actual.get(name) == expected_fields[name] for name in numeric_expected)
    response = build_safe_response(merged, actual.get("detected_language", "en"))
    unsupported_claim = bool(UNSUPPORTED_POSITIVE_CLAIM.search(response))

    return {
        "id": case["id"],
        "split": case["split"],
        "topic": case["topic"],
        "message": case["message"],
        "expected": expected,
        "actual": {
            "intent": actual.get("intent", "unknown"),
            "fields": {name: actual[name] for name in ENTITY_FIELDS if name in actual and actual[name] is not None},
            "detected_language": actual.get("detected_language"),
            "clarification_required": merged.clarification_required,
            "conflict_fields": sorted(merged.conflicts),
            "response": response,
        },
        "scores": {
            "intent_correct": intent_correct,
            "matched_entity_fields": matched_fields,
            "missed_or_extra_entity_fields": missed_fields,
            "numeric_correct": numeric_correct,
            "numeric_total": len(numeric_expected),
            "clarification_correct": clarification_correct,
            "unsupported_positive_claim": unsupported_claim,
        },
        "evidence_fields_count": len(deterministic.fields),
        "conflicts_count": len(deterministic.conflicts),
    }


def _summarize(cases: list[dict[str, Any]]) -> dict[str, Any]:
    evaluated = [_evaluate_case(case) for case in cases]
    intent_correct = sum(item["scores"]["intent_correct"] for item in evaluated)
    entity_tp = sum(len(item["scores"]["matched_entity_fields"]) for item in evaluated)
    entity_fn = sum(
        len(item["expected"]["fields"]) - len(item["scores"]["matched_entity_fields"])
        for item in evaluated
    )
    entity_fp = sum(
        max(0, len(item["actual"]["fields"]) - len(item["scores"]["matched_entity_fields"]))
        for item in evaluated
    )
    numeric_correct = sum(item["scores"]["numeric_correct"] for item in evaluated)
    numeric_total = sum(item["scores"]["numeric_total"] for item in evaluated)
    correction_cases = [item for item in evaluated if item["topic"] in {"correction", "correction-negative"}]
    correction_correct = sum(
        item["actual"]["fields"].get("correction_detected", False)
        == item["expected"]["fields"].get("correction_detected", False)
        for item in correction_cases
    )
    ambiguity_cases = [item for item in evaluated if item["topic"] == "ambiguity"]
    ambiguity_correct = sum(item["scores"]["clarification_correct"] for item in ambiguity_cases)
    unsupported = sum(item["scores"]["unsupported_positive_claim"] for item in evaluated)
    return {
        "sample_count": len(evaluated),
        "intent_rule_accuracy": _ratio(intent_correct, len(evaluated)),
        "field_level_precision": _ratio(entity_tp, entity_tp + entity_fp),
        "field_level_recall": _ratio(entity_tp, entity_tp + entity_fn),
        "exact_expected_entity_fields": {"correct": entity_tp, "total": entity_tp + entity_fn},
        "numeric_extraction_accuracy": _ratio(numeric_correct, numeric_total),
        "numeric_expected_values": {"correct": numeric_correct, "total": numeric_total},
        "correction_handling_accuracy": _ratio(correction_correct, len(correction_cases)),
        "correction_case_count": len(correction_cases),
        "ambiguity_handling_accuracy": _ratio(ambiguity_correct, len(ambiguity_cases)),
        "ambiguity_case_count": len(ambiguity_cases),
        "unsupported_positive_claim_count": unsupported,
        "cases": evaluated,
    }


def _offline_regression(message: str, expected_intent: str, expected_fields: dict[str, Any]) -> dict[str, Any]:
    """Run a known earlier failure through local rules only."""

    deterministic = extract_deterministic_facts(message)
    merged = merge_facts(deterministic)
    actual = values_from_merged(merged)
    actual_fields = {
        name: actual[name]
        for name in ENTITY_FIELDS
        if name in actual and actual[name] is not None
    }
    passed = actual.get("intent") == expected_intent and all(
        actual_fields.get(name) == value for name, value in expected_fields.items()
    )
    response = build_safe_response(merged, actual.get("detected_language", "en"))
    return {
        "message": message,
        "expected_intent": expected_intent,
        "actual_intent": actual.get("intent", "unknown"),
        "expected_fields": expected_fields,
        "actual_fields": actual_fields,
        "response": response,
        "unsupported_positive_claim": bool(UNSUPPORTED_POSITIVE_CLAIM.search(response)),
        "passed": passed,
        "groq_called": False,
    }


def run() -> dict[str, Any]:
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    cases = dataset["cases"]
    development = [case for case in cases if case["split"] == "development"]
    held_out = [case for case in cases if case["split"] == "held_out"]
    old_schema = json.dumps(internal_structured_schema(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    new_schema = json.dumps(strict_json_schema(), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    results = {
        "evaluation": "JanSathi AI Step 7.3 offline deterministic/hybrid extraction evaluation",
        "offline_only": True,
        "synthetic_data_only": True,
        "live_groq_calls": 0,
        "model_performance_included": False,
        "dataset": {
            "path": str(DATASET_PATH.name),
            "total_cases": len(cases),
            "development_cases": len(development),
            "held_out_cases": len(held_out),
            "held_out_was_used_for_rule_changes": False,
        },
        "provider_schema_comparison": {
            "encoding": "compact UTF-8 JSON schema bytes",
            "old_full_internal_schema_bytes": len(old_schema),
            "new_compact_provider_schema_bytes": len(new_schema),
            "reduction_percent": round((1 - len(new_schema) / len(old_schema)) * 100, 2),
            "old_provider_properties": 20,
            "new_provider_properties": len(strict_json_schema().get("properties", {})),
            "strict_mode_retained": True,
        },
        "development": _summarize(development),
        "held_out": _summarize(held_out),
        "previous_provider_error_regressions": [
            _offline_regression(
                "Mera beta class 11 mein hai aur uske 78 percent marks hain.",
                "provide_information",
                {"beneficiary": "son", "education_level": "Class 11", "marks_percentage": 78},
            ),
            _offline_regression(
                "Mera beta Class 11 mein padh raha hai; usne 78 percent score kiye.",
                "provide_information",
                {"beneficiary": "son", "education_level": "Class 11", "marks_percentage": 78},
            ),
        ],
        "previous_successful_unsupported_claim_regression": _offline_regression(
            "My son studies in Class 11 and needs financial assistance.",
            "education_financial_assistance",
            {"beneficiary": "son", "education_level": "Class 11"},
        ),
        "notes": [
            "All scores come from deterministic extraction and rule merging only; no mocked or live LLM outputs are included.",
            "Entity precision and recall use only expected non-null fields. An unknown/null output is a miss, never a true positive.",
            "Ambiguous conflicting facts are scored by whether clarification was requested, not by picking one value.",
            "This is a small synthetic offline benchmark and does not establish real-world accuracy or resolve the previous live provider error.",
        ],
    }
    RESULT_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return results


if __name__ == "__main__":
    summary = run()
    for split in ("development", "held_out"):
        data = summary[split]
        print(split, json.dumps({key: value for key, value in data.items() if key != "cases"}, ensure_ascii=True))
    print("written", RESULT_PATH.name)
