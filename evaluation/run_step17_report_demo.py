"""Offline, fictional examples. No HTTP service, user data or model required."""
import asyncio
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from backend.database.session_repository import SQLiteSessions
from backend.reports.builder import build_case_file
from backend.reports.service import get_case_report
from backend.workflow.state import Session
from evaluation.run_step15_document_demo import (A, FACTS, Workflow, canonical, environment,
                                                get_candidate_documents, graph_builder)

ROOT = Path(__file__).parent
OWNER = "synthetic-report-demo"
FIXED = datetime(2026, 12, 21, 9, 0, tzinfo=timezone.utc)
MANDATORY = ("admission", "bank", "identity", "income", "marksheet")


def scenario(service="a", facts=None, documents=None, version=None, number=1):
    sid = A[:-1] + service
    meta = graph_builder._shared().graph
    base = dict(FACTS, beneficiary="son")
    if service == "b":
        base.update(income_amount=350000, academic_record_state="clear")
    base.update(facts or {})
    values = {k: v for k, v in base.items() if v is not None}
    state = Session(session_id=UUID(int=number, version=4), selected_service_id=sid, turn_id=6,
                    knowledge_pack_id=meta["knowledge_pack_id"], knowledge_mode="demo",
                    knowledge_pack_version=version or meta["knowledge_version"], collected_facts=values,
                    confirmed_facts=set(values))
    update_documents(state, dict.fromkeys(MANDATORY, "available") | (documents or {}))
    return state


def update_documents(state, documents):
    docs = get_candidate_documents(state.selected_service_id)
    for short, status in documents.items():
        key = "doc-" + short
        alias = canonical(docs[key])
        state.document_ids[alias] = key
        state.document_statuses[alias] = status


def sample(state, language="en"):
    return build_case_file(state, language, development=True, generated_at=FIXED)


def preview_examples():
    complete = scenario("b")
    for lang in ("en", "hi", "hinglish"):
        yield lang, sample(complete, lang)
    yield "incomplete", sample(scenario(facts={"student_status": None, "marks_percentage": None}, number=2))
    yield "missing", sample(scenario(documents={"income": "missing", "identity": "missing",
                                               "bank": "pending", "marksheet": "expired"}, number=3))
    yield "alternative", sample(scenario(documents={"admission": "missing", "enrollment-letter": "available"}, number=4))
    yield "review", sample(scenario("b", facts={"academic_record_state": "ambiguous"}, number=5))
    with environment("waiver"):
        yield "exemption", sample(scenario(facts={"waiver": True}, documents={"marksheet": "missing"}, number=6))


async def main():
    print("DEMONSTRATION ONLY — FICTIONAL SERVICE")
    examples = dict(preview_examples())
    folder = ROOT / "step17_examples"
    folder.mkdir(exist_ok=True)
    for key, case in examples.items():
        assert case.metadata.fictional and case.readiness
        (folder / (key + ".json")).write_text(case.model_dump_json(indent=2) + "\n", encoding="utf-8")
    changed = scenario(facts={"income_amount": 410000})
    before = sample(changed)
    changed.turn_id += 1
    changed.collected_facts["income_amount"] = 150000
    after = sample(changed)
    assert before.requirements[1].assessment_status != after.requirements[1].assessment_status
    with TemporaryDirectory() as folder:
        path = Path(folder) / "demo.sqlite"
        workflow = Workflow(development=True, repository=SQLiteSessions(path, development=True))
        state = scenario(documents={"income": "missing"})
        sid = state.session_id
        async with workflow.memory.transaction(OWNER, sid) as entry:
            entry.state = state
        temporary = await get_case_report(workflow, OWNER, sid)
        assert not path.exists() and temporary.readiness.document_readiness.numerator == 4
        await workflow.save_progress(OWNER, sid, consent=True)
        workflow = Workflow(development=True, repository=SQLiteSessions(path, development=True))
        info = await workflow.resume(OWNER, sid)
        resumed = await get_case_report(workflow, OWNER, sid)
        await workflow.run(OWNER, "Actually, mujhe income certificate mil gaya hai.", "hinglish",
                           sid, revision=info.revision)
        updated = await get_case_report(workflow, OWNER, sid)
        assert resumed.readiness == temporary.readiness and updated.readiness.document_readiness.numerator == 5
    stale = sample(scenario(version="0.0.1"))
    assert not stale.readiness and examples["en"].mock_application and examples["review"].referral
    rows = [
        ("Collected", sample(scenario())), ("Missing information", examples["incomplete"]),
        ("Missing income proof", temporary), ("Expired", sample(scenario(documents={"identity": "expired"}))),
        ("Pending", sample(scenario(documents={"income": "pending"}))), ("Alternative", examples["alternative"]),
        ("Exemption (isolated waiver fixture)", examples["exemption"]), ("Income outside range", before),
        ("Review", examples["review"]), ("Unresolved applicability", examples["incomplete"]),
        ("Corrected income", after), ("Updated proof", updated), ("SQLite resume", resumed),
        ("Temporary", temporary), ("Version mismatch", stale), ("Hindi", examples["hi"]),
        ("English", examples["en"]), ("Hinglish", examples["hinglish"]),
        ("Mock", examples["en"]), ("Referral", examples["review"])]
    for index, (label, report) in enumerate(rows, 1):
        score = report.readiness and report.readiness.document_readiness
        print(index, label, report.metadata.report_status, report.metadata.assessment_status,
              f"{score.numerator}/{score.denominator}" if score else "—", report.primary_action.label,
              report.mock_application.heading if report.mock_application else "")
        if report.readiness:
            print("  ", ", ".join(d.name + " · " + d.fulfilment_status for d in report.checklist
                                 if d.fulfilment_status != "SATISFIED_DIRECTLY"))


if __name__ == "__main__":
    with environment():
        asyncio.run(main())
