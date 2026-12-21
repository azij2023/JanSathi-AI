"""Compare synthetic cases against hand-authored expectations. No browser or network."""
import asyncio
from hashlib import sha256
import json
import logging
from pathlib import Path
import re
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient

from backend.api import routes
from backend.main import app
from backend.policy.evaluator import evaluate_service_requirements
from backend.reports.evidence import get_report_evidence
from backend.workflow.documents import checklist_for_state
from backend.workflow.state import Session
from evaluation.run_step17_report_demo import (ROOT, OWNER, MANDATORY, SQLiteSessions, Workflow,
    environment, get_candidate_documents, get_case_report, sample, scenario, update_documents)

REQ = dict(H="HUMAN_REVIEW", S="APPEARS_SATISFIED", F="APPEARS_UNSATISFIED", I="INFORMATION_MISSING",
           N="NOT_APPLICABLE")
DOC = dict(D="SATISFIED_DIRECTLY", A="SATISFIED_BY_ALTERNATIVE", M="MISSING", U="UNKNOWN", E="EXPIRED",
           P="PENDING", C="CLARIFICATION_REQUIRED", X="EXEMPT", H="HUMAN_REVIEW")
RAW = {s["source_id"]: s for s in json.loads(
    (ROOT.parent / "backend/knowledge/demo/sources.json").read_text(encoding="utf-8"))}


def references(case, service, fixture):
    sources = {s.reference: s.source_id for s in case.evidence}
    if len(set(sources.values())) != len(case.evidence):
        return False
    for s in case.evidence:
        raw = RAW[s.source_id]
        for field in ("original_text", "document_title", "section_id", "document_version", "page_number", "fictional"):
            expected = raw[field]
            if field == "original_text" and fixture == "waiver" and s.source_id == "src-documents":
                expected += " FICTIONAL isolated fixture. Waiver true exempts marksheet and marks."
            if expected != getattr(s, field):
                return False

    def ids(row):
        return {sources.get(n) for n in row.sources}

    for r in case.requirements:
        if "src-facts" not in ids(r) or (r.unit and "src-rule-" + service not in ids(r)):
            return False
    if any("src-documents" not in ids(row) for d in case.checklist for row in [d, *d.alternatives]):
        return False
    for a in [case.primary_action, *case.remaining_actions]:
        if (not a.sources or None in ids(a) or (a.document_id and "src-documents" not in ids(a))
                or (a.action_id and "src-actions" not in ids(a))):
            return False
    return {sources.get(n) for n in case.metadata.service_sources} == {"src-overview"}


def check(row):
    expected = row["expected"]
    service = row.get("service", "a")
    lang = row.get("language", "en")
    state = scenario(service, row.get("facts"), row.get("documents"))
    state.pending_question = "PRIVATE-CANARY"
    before = sample(state, lang)
    update = row.get("update", {})
    if update:
        state.turn_id += 1
        state.collected_facts.update(update.get("facts", {}))
        update_documents(state, update.get("documents", {}))
    case = sample(state, lang)
    m = case.metadata
    score = case.readiness
    received = {d.document_id: (d.fulfilment_status, d.citizen_reported_status) for d in case.checklist}
    docs = row.get("documents", {}) | update.get("documents", {})
    wanted = {"doc-" + key: (DOC[s], docs.get(key, "available"))
              for key, s in zip(MANDATORY, expected["checklist"], strict=True) if s != "-"}
    n, d, u = expected["ready"]

    def counts(metric, num, den, unresolved=0):
        return (metric.numerator, metric.denominator, metric.unresolved, metric.percentage) == (
            num, den, unresolved, None if unresolved or not den else 100 * num / den)

    facts = {f.field: f.value for f in case.citizen_information if f.value is not None}
    output = case.model_dump_json()
    latest = (m.report_revision == state.turn_id and facts == state.collected_facts and
              (not update or (m.report_id != before.metadata.report_id and
               (before.checklist != case.checklist or before.requirements != case.requirements))))
    action = case.primary_action
    mock = expected["result"] == "mock"
    checks = {
        "field_completeness": bool(facts == state.collected_facts and m.case_reference and m.service_name
            and m.knowledge_version and m.preferred_language == lang and case.authority_disclaimer and case.spoken_summary),
        "requirements": [r.assessment_status for r in case.requirements] == [REQ[s] for s in expected["requirements"]],
        "checklist": received == wanted and len(received) == len(case.checklist),
        "readiness": bool(score and counts(score.information_completeness, *expected["info"])
            and counts(score.document_readiness, n, d, u) and counts(score.evidence_coverage, d, d, u)
            and counts(score.document_status_completeness, expected["known"], d, u)),
        "evidence": references(case, service, row["fixture"]),
        "missing_information": sorted(case.missing_information) == sorted(expected["missing"]),
        "primary_action": action.code == expected["action"] and (
            "target" not in expected or action.document_id == "doc-" + expected["target"]),
        "mock_or_referral": bool(m.report_status == expected["result"] and bool(case.mock_application) == mock
            and case.referral and not case.referral.destination and (not mock or not case.mock_application.submitted)),
        "warning": bool(m.fictional and "DEMONSTRATION ONLY — FICTIONAL SERVICE" in (m.warning or "")
                        and (not mock or case.mock_application and case.mock_application.warning == m.warning)),
        "no_approval": not re.search(r"you (are|have been) (approved|eligible)|officially approved|"
                                    r"application approved|आवेदन स्वीकृत|aap eligible hain", output, re.I),
        "current": latest,
        "private": not any(s in output for s in (str(state.session_id), "session_id", "owner_reference",
                                                "PRIVATE-CANARY", "cookie", "authorization", "token")),
    }
    return checks


def timings(samples):
    return dict(n=len(samples), median_ms=round(median(samples), 3), p95_ms=round(sorted(samples)[-2], 3))


async def measure(path):
    state = scenario("b")
    p = evaluate_service_requirements(state.selected_service_id, state.collected_facts, development=True)
    c = checklist_for_state(state, p, set(), get_candidate_documents(state.selected_service_id), development=True)
    workflow = Workflow(development=True, repository=SQLiteSessions(path, development=True))
    workflow.repository.save_progress(OWNER, state, consent=True)
    times = {k: [] for k in ("case", "evidence", "sqlite_report", "public_testclient")}
    token = str(uuid4())
    public = Workflow()
    async with public.memory.transaction(sha256(token.encode()).hexdigest(), None) as entry:
        temp = entry.state = Session(session_id=entry.state.session_id, turn_id=1,
                                     collected_facts={"education_level": "Class 11"})
    with patch.object(routes, "workflow", public):
        client = TestClient(app)
        for i in range(41):
            start = perf_counter()
            case = sample(state)
            built = perf_counter()
            get_report_evidence(p, c)
            traced = perf_counter()
            await get_case_report(workflow, OWNER, state.session_id)
            loaded = perf_counter()
            response = client.get(f"/api/v1/sessions/{temp.session_id}/report",
                                  headers={"authorization": "Session " + token})
            end = perf_counter()
            assert response.status_code == 200
            if i:
                for name, seconds in zip(times, (built-start, traced-built, loaded-traced, end-loaded)):
                    times[name].append(seconds * 1000)
        client.close()
    return dict(latency={k: timings(v) for k, v in times.items()},
                json_bytes=len(case.model_dump_json().encode()), public_json_bytes=len(response.content))


def main():
    for logger in ("httpx", "httpx2"):
        logging.getLogger(logger).setLevel(logging.WARNING)
    rows = json.loads((ROOT / "step17_report_cases.json").read_text(encoding="utf-8"))
    results = []
    for row in rows:
        with environment(row["fixture"]):
            checks = check(row)
        results.append(dict(id=row["id"], fixture=row["fixture"], failures=[k for k, v in checks.items() if not v]))
    metrics = {}
    for group in ["all", "canonical", "waiver"]:
        subset = [r for r in results if group == "all" or r["fixture"] == group]
        metrics[group] = {key: [sum(key not in r["failures"] for r in subset), len(subset)] for key in checks}
        metrics[group]["matched"] = [sum(not r["failures"] for r in subset), len(subset)]
    with environment(), TemporaryDirectory() as folder:
        performance = asyncio.run(measure(Path(folder) / "test.db"))
    violations = {k: [len(rows) - metrics["all"][k][0], len(rows)] for k in ("no_approval", "current", "private")}
    result = dict(scope="Fictional structured output only. PDF quality assessed separately.",
                  metrics=metrics, violations=dict(zip(("approval", "stale", "leakage"), violations.values())),
                  performance=performance, cases=results)
    (ROOT / "step17_report_results.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(metrics["all"], performance)
    for r in results:
        if r["failures"]:
            print(r)
    if metrics["all"]["matched"][0] != len(rows):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
