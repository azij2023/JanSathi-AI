"""Fictional, offline examples. Run with python -m evaluation.run_step15_document_demo."""
import asyncio
import sys
import json
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from backend import config
from backend.documents.checklist import build_checklist
from backend.documents.schemas import DocumentObservation
from backend.knowledge import graph_builder
from backend.knowledge.loader import load_knowledge_pack
from backend.knowledge.schemas import ConditionExpression
from backend.policy.evaluator import evaluate_service_requirements
from backend.workflow.documents import canonical, get_candidate_documents
from backend.workflow.service import Workflow

ROOT = Path(__file__).parent
A = "demo-student-support-a"
FACTS = dict(education_level="Class 11", income_amount=150000, income_owner="family",
             income_period="annual", marks_percentage=78, student_status="enrolled")


def cases():
    return json.loads((ROOT / "step15_document_cases.json").read_text(encoding="utf-8"))


def fixture_pack(name):
    pack = load_knowledge_pack("demo").pack
    pack.manifest.pack_id += "-isolated-" + name
    source = next(s for s in pack.sources if s.source_id == "src-documents")
    if name == "threshold":
        doc = next(d for d in pack.documents if d.document_id == "doc-income")
        doc.applicable_when = ConditionExpression(field="annual_family_income", operator="lte", value=300000)
        source.original_text = ("FICTIONAL isolated threshold fixture. Identity, bank and marksheet required. "
            "Admission or school letter for enrolled students. Income proof only for annual family income "
            "at or below 300000. Guardian bank proof for minors.")
    elif name in {"waiver", "overlap"}:
        source.original_text += " FICTIONAL isolated fixture. Waiver true exempts marksheet and marks."
        for i in range(2 if name == "overlap" else 1):
            rule = pack.exceptions[0].model_copy(deep=True)
            rule.exception_id = f"fixture-waiver-{i}"
            rule.condition = ConditionExpression(field="waiver", operator="eq", value=True)
            rule.effect = "exempt"
            rule.explanation.en = "Isolated fictional marks waiver"
            rule.explanation.hi = "काल्पनिक अंक छूट"
            rule.source_ids = ["src-documents"]
            rule.affected_requirement_ids = ["req-a-marks"]
            rule.affected_document_ids = ["doc-marksheet"]
            rule.alternative_document_ids = []
            pack.exceptions.append(rule)
            pack.services[0].exception_ids.append(rule.exception_id)
    else:
        raise ValueError(name)
    return pack


@contextmanager
def environment(fixture="canonical"):
    # Isolated evaluation process only. Never change loader rules or bundled data.
    with patch.multiple(config, KNOWLEDGE_MODE="demo", KNOWLEDGE_PACK_PATH=None, GROQ_API_KEY=None):
        if fixture == "canonical":
            yield
        else:
            graph = graph_builder.build_knowledge_graph(fixture_pack(fixture))
            with patch.object(graph_builder, "_cached", return_value=graph):
                yield


def assess(facts, statuses, service=A):
    report = evaluate_service_requirements(service, facts, development=True)
    obs = [DocumentObservation(document_id=k, citizen_reported_status=v) for k, v in statuses.items()]
    return build_checklist(report, facts, obs, development=True)


async def perform(case):
    service = "demo-student-support-" + case["service"]
    facts = {k: v for k, v in {**FACTS, **case["facts"]}.items() if v is not None}
    statuses = case["observations"]
    initial = assess(facts, statuses, service)
    if not case["turns"]:
        return initial, initial, statuses, []
    workflow = Workflow(development=True)
    docs = get_candidate_documents(service)
    async with workflow.memory.transaction("synthetic", None) as entry:
        session = entry.state
        session.selected_service_id = service
        session.collected_facts = facts
        session.document_statuses = {canonical(docs[k]): v for k, v in statuses.items()}
        session.document_checklist = initial
    replies = []
    for message in case["turns"]:
        language = "hi" if any("ऀ" <= c <= "ॿ" for c in message) else "hinglish" if any(
            term in message.lower() for term in ("hai", "nahi", "mere")) else "en"
        turn = await workflow.run("synthetic", message, language, session.session_id)
        replies.append(turn.assistant_response)
    observed = {k: turn.document_statuses.get(canonical(d), "unknown") for k, d in docs.items()}
    return initial, turn.document_checklist, observed, replies


async def main():
    print("FICTIONAL DEMONSTRATION ONLY | Self-reports | No official verification or decision")
    for number, case in enumerate(cases()[:20], 1):
        with environment(case["fixture"]):
            before, result, _, replies = await perform(case)
            metric = result.readiness.document_readiness
            old = before.readiness.document_readiness
            print(number, case["name"], case["fixture"], result.service_id,
                  f"{old.numerator}/{old.denominator} -> {metric.numerator}/{metric.denominator}",
                  metric.status, "unresolved", metric.unresolved, result.primary_action.code)
            print("  ", ", ".join(f"{i.document_id} {i.citizen_reported_status} {i.fulfilment_status}"
                  + (f" via {i.accepted_alternative_id}" if i.accepted_alternative_id else "")
                  for i in result.items))
            for message, reply in zip(case["turns"], replies):
                print("  ", message, "->", reply)


def preview_data():
    """Allowlist a few canonical synthetic outputs. No session state or arbitrary inputs."""
    examples = []
    for index in (3, 12, 47, 10, 9, 32):
        case = cases()[index]
        with environment():
            facts = {k: v for k, v in {**FACTS, **case["facts"]}.items() if v is not None}
            result = assess(facts, case["observations"], "demo-student-support-" + case["service"])
            data = result.model_dump(include={"service_id", "fictional", "basis", "knowledge_pack_version",
                "readiness", "primary_action", "items"})
            refs = {}
            for item in data["items"]:
                for ref in item["evidence_references"]:
                    refs[ref["source_id"]] = ref
            data["sources"] = list(refs.values())
            data["items"] = [i.model_dump(include={"document_name", "document_id", "mandatory",
                "citizen_reported_status", "fulfilment_status", "accepted_alternative_id", "supporting_source_ids",
                "missing_information"}) | {"alternatives": [a.model_dump(include={"document_id", "document_name",
                    "applicability_status", "citizen_reported_status", "human_review_required"}) for a in i.alternatives]}
                for i in result.items if i.fulfilment_status != "NOT_APPLICABLE"]
            data["primary_action"] = result.primary_action.model_dump(exclude={"evidence_references"})
            examples.append(data)
    return examples


if __name__ == "__main__":
    if sys.argv[1:] == ["--preview"]:
        target = ROOT.parent / "frontend/src/dev/documentExamples.json"
        target.parent.mkdir(exist_ok=True)
        target.write_text(json.dumps(preview_data(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    else:
        asyncio.run(main())
