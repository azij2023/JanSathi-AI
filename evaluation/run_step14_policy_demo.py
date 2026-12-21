"""Fictional comparisons only. No provider, retrieval model or rule generation."""
import asyncio
from backend import config
from backend.knowledge import graph_queries as q
from backend.policy.evaluator import _base, evaluate_service_requirements
from backend.policy.exceptions import effective_status, evaluate_exception
from backend.policy.schemas import Status
from backend.workflow.service import Workflow

A, B = "demo-student-support-a", "demo-student-support-b"


def demo(sid, facts, conflicts=()):
    if config.KNOWLEDGE_MODE != "demo" or config.KNOWLEDGE_PACK_PATH:
        raise SystemExit("Only the bundled fictional pack is permitted")
    return evaluate_service_requirements(sid, facts, development=True, conflicts=conflicts)


def fixture(name, facts, base):
    """Logic-only fixtures: do not attach canonical citations to invented conditions."""
    if name == "conditional":
        req = q.get_node_summary("requirement", "req-a-marks")
        req["applicable_when"] = q.get_node_summary("document", "doc-admission")["applicable_when"]
        app, _, _, status = _base(req, q.get_requirement_rules(req["requirement_id"]), facts, ())
        return status, app.truth
    if name != "exemption":
        raise ValueError(name)
    record = dict(exception_id="fixture-only", effect="exempt", affected_requirement_ids=["fixture-only"],
                  condition={"field": "student_status", "operator": "eq", "value": "minor"})
    exception = evaluate_exception(record, facts)
    return effective_status(base, [exception])[0], exception.evaluation.truth


async def main():
    print("Fictional data only; no eligibility decision.")
    rules = q.get_service_rules(A) if config.KNOWLEDGE_MODE == "demo" else []
    ceiling = next(r["expected_value"][1] for r in rules if r["field"] == "annual_family_income")
    floor = next(r["expected_value"] for r in rules if r["field"] == "previous_marks")
    facts = dict(education_level="Class 11", annual_family_income=ceiling, previous_marks=floor, student_status="enrolled")
    result = demo(A, facts)
    print("1 executable comparisons", [(r.field_name, r.assessment_status.value) for r in result.requirements])
    for index, change, key in [(2, dict(annual_family_income=ceiling+1), 1),
                               (3, dict(previous_marks=floor-5), 2), (4, {}, 1),
                               (5, dict(previous_marks=None), 2)]:
        r = demo(A, facts | change).requirements[key]
        print(index, r.assessment_status, r.rules[0].difference, r.rules[0].difference_unit, r.supporting_source_ids)
    for index, values in [(6, {"student_status": "applying"}), (7, {})]:
        print(index, "isolated applicability fixture", fixture("conditional", values, Status.APPEARS_SATISFIED))
    w = Workflow(development=True)
    initial = await w.run("synthetic", f"I scored {floor-5} percent.", service_id=A)
    fixed = await w.run("synthetic", f"Actually I scored {floor} percent.", sid=initial.session_id)
    print("8 correction", initial.requirement_assessments[2].assessment_status, fixed.requirement_assessments[2].assessment_status)
    print("9 isolated exemption fixture", fixture("exemption", {"student_status": "minor"}, Status.APPEARS_UNSATISFIED))
    print("9 actual minor document alternative", demo(A, {"student_status": "minor"}).exceptions[0].alternative_document_ids)
    print("10 inactive exception", result.exceptions[0].evaluation.truth)
    print("11 unclear record", demo(B, dict(previous_marks=78, academic_record_state="ambiguous")).requirements[2].assessment_status)
    print("12 conflict", demo(A, facts, ["previous_marks"]).requirements[2].assessment_status)
    print("13 personal income", demo(A, dict(income_amount=100, income_owner="personal", income_period="annual")).requirements[1].assessment_status)
    print("14 approximate", demo(A, facts | dict(income_approximate=True)).requirements[1].assessment_status)
    print("15 official decision request", (await w.run("synthetic", "Am I officially eligible?", sid=initial.session_id)).response_type)


if __name__ == "__main__":
    asyncio.run(main())
