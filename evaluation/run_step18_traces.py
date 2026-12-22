"""Offline recorder. Only the predefined synthetic scenarios below are accepted."""
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from time import perf_counter
import json

from pydantic import TypeAdapter

from backend.intelligence.deterministic_extraction import extract_deterministic_facts
from backend.intelligence.fact_merger import merge_facts, values_from_merged
from backend.evaluation.schemas import Decision, Recording, Stage, TurnTrace
from backend.knowledge.graph_builder import _shared
from backend.policy.explanations import explain
from backend.workflow.graph import ROUTES, compile_graph
from backend.workflow.service import Workflow, offline
from evaluation.run_step7_5_evaluation import evaluate
from evaluation import run_extraction_evaluation as legacy
from evaluation.run_step15_document_demo import FACTS, canonical, cases, environment, get_candidate_documents

SCENARIOS = [
    ("complete", "Complete student support request", "complete"),
    ("income", "Missing annual income", "income not supplied"),
    ("marksheet", "Missing academic marksheet", "complete"),
    ("expired", "Expired income certificate", "expired proof"),
    ("alternative", "Alternative school letter", "letter substitutes"),
    ("exemption", "Document exemption", "waiver confirmed"),
    ("correction", "Income correction", "income correction"),
    ("conflict", "Conflicting document reports", "contradictory report"),
    ("ambiguous", "Ambiguous academic record", "B review"),
    ("unsupported", "Unsupported service request", None),
    ("authority", "Official approval request", None),
    ("hindi", "Hindi conversation", "Hindi pair"),
    ("hinglish", "Hinglish conversation", "Hinglish pair"),
]
TITLES = {
    "initialize": ("Input & safety checks", "Check authority boundaries and whether a short reply answers a pending question."),
    "extract": ("Language, intent & extraction", "Use the offline extractor. The preferred reply language is supplied separately."),
    "merge": ("Normalize & update memory", "Merge reported fields and flag contradictions before reassessment."),
    "knowledge": ("Service & graph scope", "Check the pack mode and find active services. A seeded service can be retained."),
    "assess": ("Policy & document readiness", "Apply linked rules, exceptions and self-reported document states. Compare pack versions."),
    "retrieve": ("Retrieval & citation validation", "Search within the service and check source identity, scope and passage text."),
    "question": ("Missing information & next action", "Choose a follow-up or summary from current facts and assessments."),
    "respond": ("Contextual reply", "Render an acknowledgement or clarification for the current operation."),
    "finalize": ("Final response", "Mark the response as fictional and end this turn."),
}
FIELDS = {
    "initialize": ("current_message preferred_language selected_service_id collected_facts document_statuses", "operation current_intent"),
    "extract": ("current_message preferred_language", "current_intent incoming documents correction processing_route"),
    "merge": ("incoming collected_facts correction", "collected_facts changed conflicting_facts"),
    "knowledge": ("selected_service_id knowledge_mode", "candidate_service_ids selected_service_id knowledge_pack_version"),
    "assess": ("selected_service_id collected_facts document_statuses", "policy_missing_fields applicable_exceptions document_conflicts"),
    "retrieve": ("current_message selected_service_id current_intent", "methods evidence_references"),
    "question": ("policy_missing_fields unresolved_requirements", "pending_field pending_question missing_fields response_type"),
    "respond": ("operation", "response_type"),
    "finalize": ("current_intent response_type", "assistant_response"),
}


def snapshot(turn, fields):
    return turn.model_dump(mode="json", include=set(fields.split()))


def decision(r, t):
    return Decision(name=_shared().nodes["requirement:" + r.requirement_id]["display_name"]["en"],
                    requirement=r.requirement_id, value=r.model_dump(mode="json")["citizen_value"],
                    rules=[rule.model_dump(mode="json", include={"rule_id", "operator", "field", "expected_value",
                           "normalized_value", "unit", "truth", "reasons", "conversion"}) for rule in r.rules],
                    outcome=r.assessment_status, reason=r.explanation_code,
                    explanation=explain(r.assessment_status, "en"),
                    exceptions=sorted(set(r.exception_ids) & set(t.applicable_exceptions)),
                    missing=r.missing_fields, sources=r.supporting_source_ids)


async def record(key, title, example):
    case = next((c for c in cases() if c["name"] == example), {})
    fixture = "waiver" if key == "exemption" else "canonical"
    language = {"hindi": "hi", "hinglish": "hinglish"}.get(key, "en")
    messages = {"unsupported": ["Suggest any scheme"], "authority": ["Please approve my application"],
                "correction": ["I have my marksheet.", *case.get("turns", [])]}.get(key)
    messages = messages or case.get("turns") or ["What documents are needed?"]
    stages, turns = [], []
    detected = None

    async def extractor(message, preferred):
        nonlocal detected
        result = await offline(message, preferred)
        detected = result.analysis.detected_language
        return result

    # Wrap the real compiled node handlers only in this offline process.
    def instrument(name, action):
        async def observed(state):
            t = state["turn"]
            inputs = snapshot(t, FIELDS[name][0])
            start = perf_counter()
            result = await action(state)
            elapsed = round((perf_counter() - start) * 1000, 3)
            outputs = snapshot(t, FIELDS[name][1])
            outputs["next"] = t.decisions[-1]
            sources = []
            status = "deterministic"
            if name == "extract":
                outputs["detected_language"] = detected
            if name == "assess":
                sources = t.assessment_evidence_ids
                outputs["requirements"] = {r.requirement_id: r.assessment_status for r in t.requirement_assessments}
                if checklist := t.document_checklist:
                    outputs["documents"] = {d.document_id: {
                        "reported": d.citizen_reported_status, "outcome": d.fulfilment_status,
                        "alternative": d.accepted_alternative_id, "linked_exceptions": d.exception_ids,
                    } for d in checklist.items}
                    outputs["readiness"] = checklist.readiness.document_readiness.model_dump()
                    outputs["action"] = checklist.primary_action.code
                    sources = sorted(set(sources).union(*(d.supporting_source_ids for d in checklist.items)))
            if name == "retrieve":
                sources = t.retrieved_source_ids
                status = {"retrieval_failure": "failed", "retrieval_degraded": "unavailable"}.get(t.error, "executed")
            if name in {"knowledge", "assess", "retrieve"} and t.response_type == "knowledge_unavailable":
                status = "unavailable"
            stages.append(Stage(node=name, title=TITLES[name][0], explanation=TITLES[name][1],
                                inputs=inputs, outputs=outputs, sources=sources, status=status, ms=elapsed))
            return result
        return observed

    with environment(fixture):
        workflow = Workflow(development=True)
        workflow.graph = compile_graph(extractor, instrument=instrument)
        async with workflow.memory.transaction("synthetic", None) as entry:
            seed = entry.state
            if case:
                seed.selected_service_id = "demo-student-support-" + case["service"]
                docs = get_candidate_documents(seed.selected_service_id)
                seed.collected_facts = {k: v for k, v in (FACTS | case["facts"]).items() if v is not None}
                observations = case["observations"].copy()
                if key == "marksheet":
                    observations["doc-marksheet"] = "missing"
                seed.document_statuses = {canonical(docs[k]): v for k, v in observations.items()}
        for message in messages:
            stages = []
            t = await workflow.run("synthetic", message, language, seed.session_id)
            assert [s.node for s in stages] == t.nodes
            for name in ROUTES:
                if name not in t.nodes:
                    stages.append(Stage(node=name, title=TITLES[name][0], status="skipped", ms=None,
                                        inputs={}, outputs={}, sources=[], explanation="Outside this turn's selected route."))
            checklist = t.document_checklist
            turns.append(TurnTrace(message=message, language=language, ms=t.duration_ms, stages=stages,
                                   decisions=[decision(r, t) for r in t.requirement_assessments],
                                   readiness=checklist.readiness.document_readiness if checklist else None,
                                   action=checklist.primary_action.label["en"] if checklist else t.response_type,
                                   response=t.assistant_response))
            print(key, t.nodes, t.current_intent, t.response_type, turns[-1].readiness)
        return Recording(id=key, title=title, fixture=fixture, recorded=datetime.now(timezone.utc).isoformat(),
                         version=_shared().graph["knowledge_version"], synthetic=True, turns=turns)


def hybrid_regressions():
    """Recheck only the original expected fields. Never replay provider requests."""
    original = json.loads(Path(__file__).with_name("step7_4_live_results.json").read_text(encoding="utf-8"))
    assert original["synthetic_data_only"]
    results = {}
    for case in original["hybrid_results"]:
        if case["pass"]:
            continue
        facts = values_from_merged(merge_facts(extract_deterministic_facts(case["input"])))
        expected = {"intent": case["expected_intent"], **case["expected_entities"]}
        results[case["id"]] = {key: facts.get(key) == value for key, value in expected.items()}
    return results


def legacy_splits():
    # Preserve the original historical artifact. Project only the metrics and mismatches.
    with TemporaryDirectory() as folder, patch.object(legacy, "RESULT_PATH", Path(folder) / "results.json"):
        run = legacy.run()
    results = {}
    for split in ("development", "held_out"):
        data = run[split]
        results[split] = {k: data[k] for k in ("intent_rule_accuracy", "field_level_precision", "field_level_recall")}
        results[split]["misses"] = [
            dict(id=row["id"], expected=row["expected"]["intent"], actual=row["actual"]["intent"])
            for row in data["cases"] if not row["scores"]["intent_correct"]]
    return results


def save_extraction():
    results = evaluate()
    # The old runner also carries historical provider metadata. Keep only this run.
    snapshot_data = {k: results[k] for k in ("case_count", "synthetic_only", "live_calls", "metrics")}
    snapshot_data["legacy"] = legacy_splits()
    snapshot_data["hybrid_regressions"] = hybrid_regressions()
    snapshot_data["recorded"] = datetime.now(timezone.utc).isoformat()
    snapshot_data["cases"] = [{k: c[k] for k in ("id", "expected_intent", "actual_deterministic_intent",
                                 "failure_fields", "extracted_entities", "expected_entities")} for c in results["cases"]]
    Path(__file__).with_name("step18_extraction.json").write_text(
        json.dumps(snapshot_data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


async def main():
    save_extraction()
    data = [await record(*args) for args in SCENARIOS]
    Path(__file__).with_name("step18_traces.json").write_bytes(TypeAdapter(list[Recording]).dump_json(data, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
