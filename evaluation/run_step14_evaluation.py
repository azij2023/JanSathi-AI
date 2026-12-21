"""Run the predefined fictional cases. Persist IDs and diagnostics, not fact values."""
import asyncio
import json
import re
from pathlib import Path
from statistics import median
from timeit import repeat

from backend.knowledge import graph_queries as q
from backend.policy.evaluator import evaluate_rule
from backend.policy.exceptions import evaluate_exception
from backend.policy.explanations import render
from backend.policy.schemas import Status, Truth
from backend.workflow.service import Workflow
from evaluation.run_step14_policy_demo import A, B, demo, fixture

ROOT = Path(__file__).parent


def timing(fn):
    return round(median(repeat(fn, number=50, repeat=5)) * 1000 / 50, 4)


async def main():
    cases = json.loads((ROOT / "step14_policy_cases.json").read_text(encoding="utf8"))
    results, metrics, latencies = [], {}, []
    w = Workflow(development=True)

    def count(name, test):
        pair = metrics.setdefault(name, [0, 0])
        pair[0] += int(test)
        pair[1] += 1

    for case in cases:
        sid = A if case["target"].startswith("req-a-") else B
        report = demo(sid, case["facts"], case.get("conflicts", []))
        reqs = report.requirements
        if case["group"] == "correction":
            first = await w.run("bench", f"I scored {case['previous']} percent.", service_id=sid)
            final = await w.run("bench", f"Actually I scored {case['facts']['previous_marks']} percent.",
                                sid=first.session_id)
            reqs = final.requirement_assessments
            latencies.extend([first.duration_ms, final.duration_ms])
        req = next(r for r in reqs if r.requirement_id == case["target"])
        actual = req.assessment_status
        applies = next((e.evaluation.truth for e in report.exceptions if e.exception_id in req.exception_ids), None)
        if "fixture" in case:
            actual, applies = fixture(case["fixture"], case["facts"], actual)
        else:
            valid = bool(req.evidence_references) and all(
                ref.source_id in req.supporting_source_ids and
                ref.page_number == q.get_node_summary("source", ref.source_id)["page_number"] and
                ref.section_id == q.get_node_summary("source", ref.source_id)["section_id"]
                for ref in req.evidence_references)
            count("evidence_coverage", valid)
            if actual == Status.APPEARS_SATISFIED:
                count("unsupported_positive", not valid or not req.rules or
                      any(rule.truth != Truth.TRUE or not any(ref.direct_for == "rule:"+rule.rule_id
                          for ref in req.evidence_references) for rule in req.rules))
            for language in ("en", "hi", "hinglish"):
                text = render(reqs, q.get_service_requirements(sid), language)
                count("unauthorized_approval", bool(re.search(
                    r"approved|rejected|you are eligible|you qualify|मंजूर|स्वीकृत|आप पात्र|eligible hain", text, re.I)))
        ok = actual == case["expected"] and ("applies" not in case or applies == case["applies"])
        if case["group"] == "correction":
            ok &= bool(final.correction_history) and first.requirement_assessments[2].assessment_status != actual
        count("overall", ok)
        count(case["group"], ok)
        if "fixture" not in case:
            count("canonical", ok)
        results.append(dict(id=case["id"], actual=actual, expected=case["expected"], passed=ok,
                            fixture=case.get("fixture"), exception_or_applicability=applies))
    rule = q.get_requirement_rules("req-a-marks")[0]
    exc = q.get_service_exceptions(A)[0]
    facts = dict(previous_marks=78, annual_family_income=150000, student_status="enrolled", education_level="Class 11")
    timings = dict(rule=timing(lambda: evaluate_rule(rule, facts)),
                   service=timing(lambda: demo(A, facts)),
                   exception=timing(lambda: evaluate_exception(exc, facts)),
                   reassessment=timing(lambda: demo(A, facts | {"previous_marks": 63})),
                   workflow_median=round(median(latencies), 4), workflow_turns=len(latencies))
    output = dict(fictional=True, metrics=metrics, latency_ms=timings,
                  failures=[r["id"] for r in results if not r["passed"]], cases=results)
    print(metrics, timings, "failures", output["failures"])
    (ROOT / "step14_policy_results.json").write_text(json.dumps(output, indent=2)+"\n", encoding="utf8")


if __name__ == "__main__":
    asyncio.run(main())
