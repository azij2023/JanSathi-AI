"""Offline, no-network evaluation for the predeclared Step 7.5 cases."""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.intelligence.deterministic_extraction import extract_deterministic_facts
from backend.intelligence.fact_merger import merge_facts, values_from_merged
from backend.intelligence.response_templates import build_response_decision

ROOT = Path(__file__).resolve().parents[1]
DATASET_PATH = ROOT / "evaluation" / "step7_5_fresh_cases.json"


def _flatten(prefix: str, value: object) -> dict[str, object]:
    if isinstance(value, dict):
        output: dict[str, object] = {}
        for key, child in value.items():
            output.update(_flatten(f"{prefix}.{key}" if prefix else str(key), child))
        return output
    return {prefix: value}


def _entities(values: dict[str, object]) -> dict[str, object]:
    output: dict[str, object] = {}
    for key, value in values.items():
        if key in {"intent", "detected_language", "available_documents", "missing_documents"}:
            continue
        if isinstance(value, dict):
            output.update(_flatten(key, value))
        else:
            output[key] = value
    return output


def _matches(actual: dict[str, object], key: str, expected: object) -> bool:
    # An omitted false flag is equivalent to the schema's false default.
    actual_value = actual.get(key, False if expected is False else None)
    return actual_value == expected


def evaluate() -> dict[str, object]:
    dataset = json.loads(DATASET_PATH.read_text(encoding="utf-8"))
    rows: list[dict[str, object]] = []
    intent_correct = entity_correct = entity_expected = entity_predicted = 0
    numeric_correct = numeric_total = correction_correct = correction_total = 0
    document_correct = document_total = clarification_consistent = 0
    routes = {"deterministic_local": 0, "provider_required_or_fallback": 0}
    unsupported_positive_claims = 0

    for case in dataset["cases"]:
        extraction = extract_deterministic_facts(case["input"])
        merged = merge_facts(extraction)
        values = values_from_merged(merged)
        intent = str(values.get("intent", "unknown"))
        route = "deterministic_local" if extraction.intent_decision.decisive else "provider_required_or_fallback"
        routes[route] += 1
        if intent == case["expected_intent"]:
            intent_correct += 1

        expected_entities = _flatten("", case.get("expected_entities", {}))
        actual_entities = _entities(values)
        matched = sum(_matches(actual_entities, key, value) for key, value in expected_entities.items())
        entity_correct += matched
        entity_expected += len(expected_entities)
        entity_predicted += len(actual_entities)
        for field in ("income_amount", "marks_percentage"):
            if field in case.get("expected_entities", {}):
                numeric_total += 1
                numeric_correct += values.get(field) == case["expected_entities"][field]
        if "correction_detected" in case.get("expected_entities", {}):
            correction_total += 1
            correction_correct += values.get("correction_detected", False) == case["expected_entities"]["correction_detected"]
        for key, expected_state in case.get("expected_entities", {}).get("document_states", {}).items():
            document_total += 1
            document_correct += values.get("document_states", {}).get(key) == expected_state

        decision = build_response_decision(merged, case["language"], route)
        if decision.clarification_required:
            consistent = bool(decision.clarification_question and decision.clarification_question in decision.response)
        else:
            consistent = decision.clarification_question is None
        clarification_consistent += consistent
        if re.search(r"\b(?:you are eligible|i recommend this scheme|these documents are required|you will be approved)\b", decision.response, re.I):
            unsupported_positive_claims += 1
        entity_errors = [key for key, value in expected_entities.items() if not _matches(actual_entities, key, value)]
        row_pass = intent == case["expected_intent"] and not entity_errors and consistent
        rows.append({
            "id": case["id"],
            "expected_intent": case["expected_intent"],
            "actual_deterministic_intent": intent,
            "processing_route": route,
            "expected_entities": case.get("expected_entities", {}),
            "extracted_entities": actual_entities,
            "clarification_required": decision.clarification_required,
            "clarification_reason": decision.clarification_reason,
            "response_type": decision.response_type,
            "response": decision.response,
            "clarification_metadata_consistent": consistent,
            "pass": row_pass,
            "failure_fields": entity_errors,
        })

    total = len(rows)
    precision = entity_correct / entity_predicted if entity_predicted else 0.0
    recall = entity_correct / entity_expected if entity_expected else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "live_provider_verification": {
            "model": "openai/gpt-oss-20b",
            "provider_schema_bytes": 436,
            "provider_schema_strict": True,
            "outbound_requests": 4,
            "automatic_retries": 0,
            "results": [
                {"id":"E1","input":"Mera beta class 11 mein hai aur uske 78 percent marks hain.","experiment":"1024 completion tokens; other parameters unchanged","http_status":200,"error_code":None,"structured_output_valid":True,"predicted_intent":"provide_information","prompt_tokens":396,"completion_tokens":163,"finish_reason":"stop","latency_ms":699},
                {"id":"E2","input":"My son studies in Class 11 and needs financial assistance for his education.","experiment":"1024 completion tokens; other parameters unchanged","http_status":200,"error_code":None,"structured_output_valid":True,"predicted_intent":"education_financial_assistance","prompt_tokens":385,"completion_tokens":98,"finish_reason":"stop","latency_ms":533},
                {"id":"E3","input":"मेरे परिवार की सालाना आय डेढ़ लाख रुपये है।","experiment":"1024 completion tokens; other parameters unchanged","http_status":200,"error_code":None,"structured_output_valid":True,"predicted_intent":"provide_information","prompt_tokens":389,"completion_tokens":166,"finish_reason":"stop","latency_ms":711},
                {"id":"E4","input":"Mera beta class 11 mein hai aur uske 78 percent marks hain.","experiment":"1024 completion tokens and reasoning_effort=low","http_status":200,"error_code":None,"structured_output_valid":True,"predicted_intent":"provide_information","prompt_tokens":348,"completion_tokens":38,"finish_reason":"stop","latency_ms":511}
            ],
            "structured_success_rate": {"success": 4, "total": 4, "rate": 1.0},
            "http_400_rate": {"count": 0, "total": 4, "rate": 0.0},
            "mean_latency_ms": 613.5,
            "known_token_usage": {"prompt": 1518, "completion": 465, "total": 1983},
            "completion_budget_hypothesis": {
                "assessment": "supported_but_not_proven",
                "evidence": "All four requests validated at 1024 tokens; the original Hinglish request used 163 completion tokens, above the prior application hard cap of 128.",
                "caveat": "The earlier 400 responses did not expose a safe truncation indicator, and provider generation can vary. Increased budget is a plausible contributor, not a confirmed sole cause."
            },
            "previous_step_7_4_failures": {
                "same_hinglish_input_tested_again": "success in E1 and E4",
                "previous_english_input_tested_again": "success in E2",
                "previous_hindi_input_tested_again": "success in E3",
                "second_distinct_hinglish_failure_retested": False
            },
            "json_validate_failed_recurred": False
        },
        "dataset": dataset["dataset"],
        "case_count": total,
        "synthetic_only": True,
        "live_calls": 0,
        "metrics": {
            "deterministic_intent_accuracy": {"correct": intent_correct, "total": total, "rate": round(intent_correct / total, 4)},
            "entity_precision": {"correct": entity_correct, "predicted": entity_predicted, "rate": round(precision, 4)},
            "entity_recall": {"correct": entity_correct, "expected": entity_expected, "rate": round(recall, 4)},
            "entity_f1": {"rate": round(f1, 4)},
            "numeric_extraction_accuracy": {"correct": numeric_correct, "total": numeric_total, "rate": round(numeric_correct / numeric_total, 4) if numeric_total else None},
            "correction_accuracy": {"correct": correction_correct, "total": correction_total, "rate": round(correction_correct / correction_total, 4) if correction_total else None},
            "document_state_accuracy": {"correct": document_correct, "total": document_total, "rate": round(document_correct / document_total, 4) if document_total else None},
            "clarification_consistency": {"consistent": clarification_consistent, "total": total, "rate": round(clarification_consistent / total, 4)},
            "processing_routes": routes,
            "unsupported_positive_claim_count": unsupported_positive_claims,
        },
        "cases": rows,
        "limitations": [
            "Small manually authored synthetic examples do not represent real citizen language, dialect variation, speech transcription noise, or service-domain prevalence.",
            "Offline intent scores measure deterministic routing only; unknown cases would require a provider and are not scored as successful LLM inference.",
            "Entity metrics use exact field-value matches and the predeclared expectations; they do not establish production accuracy.",
        ],
    }


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(evaluate(), ensure_ascii=False, indent=2))
