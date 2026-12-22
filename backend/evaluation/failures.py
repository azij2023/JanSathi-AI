"""Historical observations, without prompts, responses or provider diagnostics."""
from .benchmarks import HYBRID, artifact
from .schemas import Failure


def failures():
    rows = []

    def add(scenario, component, category, expected, actual, status="Unresolved",
            limitation="Historical result. No verified fix for this exact case.",
            cause="Not established"):
        rows.append(Failure(scenario=scenario, component=component, category=category, expected=expected,
                            actual=actual, status=status, limitation=limitation, cause=cause))

    later = artifact("step7_5_reliability_results") or {}
    probes = later.get("live_provider_verification", {}).get("results", [])

    def provider(label, case):
        repeat = any(p["input"] == case["input"] and p["structured_output_valid"] for p in probes)
        add(label, "Provider", "Structured output", "Valid structured intent", "Schema validation failed",
            "Partially resolved" if repeat else "Unresolved",
            "A later probe passed on this input. Token budget causality and reliability remain unproven."
            if repeat else "No verified general fix. The failing schema path is unknown.",
            "Provider reported JSON validation failure. Underlying cause unknown.")

    for c in (artifact("step7_4_live_results") or {}).get("direct_provider_results", []):
        if (c.get("sanitized_error") or {}).get("provider_error_code") == "json_validate_failed":
            provider("7.4 · " + c["id"], c)
    originals = {c["id"]: c for c in later.get("cases", [])}
    for c in (artifact("step18_extraction") or {}).get("cases", []):
        for field in set(c["failure_fields"]) - set(originals.get(c["id"], {}).get("failure_fields", [])):
            expected = c["expected_entities"]
            for k in field.split("."):
                expected = expected[k]
            add("18 · " + c["id"], "Extraction", "Document state" if field.startswith("document_states") else field,
                f"{field} = {expected}", str(c["extracted_entities"].get(field, "Omitted")),
                cause=("The current rule skips future intent such as ‘need to get’. The historical label assumes an application is pending."
                       if c["id"] == "F33" else "Not established"))
    for c in later.get("cases", []):
        scenario = "7.5 · " + c["id"]
        if c["expected_intent"] != c["actual_deterministic_intent"]:
            add(scenario, "Intent", "Misclassification", c["expected_intent"], c["actual_deterministic_intent"])
        for field in c["failure_fields"]:
            expected = c["expected_entities"]
            for key in field.split("."):
                expected = expected[key]
            category = {"beneficiary": "Missed beneficiary", "previous_value": "Correction",
                        "clarification_required": "Ambiguous income"}.get(field, "Document state")
            add(scenario, "Extraction", category, f"{field} = {expected}",
                str(c["extracted_entities"].get(field, "Omitted")))
    replays = (artifact("step18_extraction") or {}).get("hybrid_regressions", {})
    for c in (artifact("step7_4_live_results") or {}).get("hybrid_results", []):
        if c["pass"]:
            continue
        label = "7.4 · " + c["id"]
        checks = replays.get(c["id"])
        resolution = ("Resolved and regression-tested",
                      "Expected fields passed on the same input in Step 18 offline. Live inference was not retested."
                      ) if checks and all(checks.values()) else ()
        if c["expected_intent"] != c["actual_intent"]:
            add(label, "Hybrid", "Intent", c["expected_intent"], c["actual_intent"], *resolution)
        if "missing_documents" in c["expected_entities"] and "available_documents" in c["extracted_entities"]:
            add(label, "Hybrid", "Document state", "Income certificate missing", "Reported available", *resolution)
        if c["expected_entities"].get("correction_detected") and not c["extracted_entities"].get("correction_detected"):
            add(label, "Hybrid", "Correction", "Detect income correction", "Correction flag missing", *resolution)
    for split in ("held_out", "development"):
        current = (artifact("step18_extraction") or {}).get("legacy", {}).get(split, {})
        for miss in current.get("misses", []):
            add("18 · " + miss["id"], "Legacy intent", split.replace("_", " "), miss["expected"], miss["actual"],
                limitation="Repeated Step 7.3 split. Scored before any provider fallback.")
        for c in (artifact("step7_3_offline_results") or {}).get(split, {}).get("cases", []):
            label = "7.3 · " + c["id"]
            if not c["scores"]["intent_correct"]:
                add(label, "Intent", split.replace("_", " "), c["expected"]["intent"], c["actual"]["intent"])
            if fields := c["scores"]["missed_or_extra_entity_fields"]:
                add(label, "Extraction", split.replace("_", " "), "Exact field matches", "Mismatch on " + ", ".join(fields))
    for c in (artifact("step7_2_diagnostics") or {}).get("application_cases", []):
        label = "7.2 · " + c["id"]
        if (c.get("provider_diagnostic") or {}).get("provider_error_code") == "json_validate_failed":
            provider(label, c)
        elif c["status"] == "live_extraction_miss_corrected_offline":
            add(label, "Extraction", "Correction", "Corrected amount", "Earlier amount retained", "Partially resolved",
                "Offline regression passed. Live correction remains unverified.")
        elif c["status"].startswith("partial"):
            missing = [k for k in c["expected_entities"] if c["actual_entities"].get(k) is None]
            add(label, "Extraction", "Incomplete fields", "All expected fields", "Missing " + ", ".join(missing))
            if c["id"] == "english_education":
                regression = (artifact("step7_3_offline_results") or {}).get(
                    "previous_successful_unsupported_claim_regression", {})
                if regression.get("passed") and regression["message"] == c["input"]:
                    add(label, "Response", "Unsupported claim", "No unsupported service promise",
                        "Implied available assistance", "Partially resolved",
                        "Step 7.3 offline regression passed. Provider behavior remains unverified.")
    for c in (artifact("step7_live_benchmark") or {}).get("results", []):
        if c["status"] in {"provider_error", "not_run"}:
            skipped = c["status"] == "not_run"
            add(f'7.1 · {c["test"]}', "Provider", "Request", "Completed benchmark",
                "Skipped" if skipped else "Request failed", "Not yet evaluated" if skipped else "Unresolved")
    for c in (artifact("step12_retrieval_results") or {}).get("methods", {}).get(HYBRID, {}).get("cases", []):
        if c["expected"] and not set(c["expected"]).intersection(c["ids"][:1]):
            add(f'12 · {c["id"]}', "Hybrid RRF", "Top rank", " or ".join(c["expected"]),
                next(iter(c["ids"]), "No hit"))
    add("Step 8", "Speech", "Evaluation gap", "Labeled multilingual speech evaluation", "Unavailable",
        "Not yet evaluated", "Synthetic smoke checks cannot establish word error rates.")
    return rows
