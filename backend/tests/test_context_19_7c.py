"""Speech-shaped text is fixed verbatim. Never record a device in CI."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from backend import config
from backend.database.session_repository import SQLiteSessions
from backend.intelligence.deterministic_extraction import extract_deterministic_facts
from backend.intelligence.llm import generate_reply
from backend.reports.builder import build_case_file
from backend.workflow import interactive
from backend.workflow.context import answer
from backend.workflow.service import Workflow
from backend.workflow.state import Turn

PARAGRAPH = "Mera beta gyarahvin kaksha mein padhta hai mere parivaar ki saalana aay dedh lakh rupaye hai mere bete ko dasvin mein athattar pratishat ank milaa hai mujhe uski padhai ke liye aarthik sahayata chahiye"


def facts(msg):
    return {k:v.value for k,v in extract_deterministic_facts(msg).fields.items()}


@pytest.fixture
def demo(monkeypatch):
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)
    retrieve = interactive.retrieve_evidence
    monkeypatch.setattr(interactive, "retrieve_evidence",
                        lambda *a, **kw: retrieve(*a, **kw, methods=["lexical", "graph"]))
    return Workflow(development=True, interactive=True)


def test_unedited_physical_transcript_and_reassessment(demo):
    async def run():
        t = await demo.run("local", PARAGRAPH, "hinglish")
        assert t.current_intent == "education_financial_assistance"
        assert not t.conflicting_facts and not t.selected_service_id
        assert t.pending_field == "income_amount" and "Class 11" in t.assistant_response
        assert t.collected_facts == dict(beneficiary="son", education_level="Class 11",
            previous_exam_level="Class 10", marks_percentage=78, marks_context="previous",
            income_amount=150000, income_period="annual", income_owner="family")
        sid = t.session_id
        for msg in ("Ji haan","Haan sahi hai","enrolled","Mere paas aae pramaan patra nahi hain."):
            t = await demo.run("local", msg, "hinglish", sid)
            assert t.selected_service_id.endswith("-a") and t.document_checklist
            assert not t.conflicting_facts and t.pending_field != "education_level"
        assert t.document_statuses["income certificate"] == "missing"
        assert {"marks_percentage","income_amount"} <= t.confirmed_facts
        report = build_case_file(t, development=True)
        assert report.readiness and report.evidence
        assert any(r.field=="support_requested" for r in report.citizen_information)
        t = await demo.run("local","Actually it is ₹4,20,000.","en",sid)
        assert not t.selected_service_id and not t.document_checklist
        assert t.pending_field=="income_amount"
        t = await demo.run("local","That's right","en",sid)
        assert t.selected_service_id.endswith("-b")
        assert t.collected_facts["income_amount"]==420000
        assert t.collected_facts["education_level"]=="Class 11"
        await demo.reset("local",sid)
        fresh = await demo.run("local","My daughter is in Class 9.")
        assert fresh.session_id!=sid and "income_amount" not in fresh.collected_facts
    asyncio.run(run())


@pytest.mark.parametrize("response",["Yes", "Yes, correct", "That's right", "Yes, Indian rupees.",
                                    "Yes, INR","Bilkul","Haan","Haan sahi hai","Ji haan","Haan rupaye mein"])
def test_currency_confirmation(response):
    t = Turn(session_id=uuid4(),current_message=response,pending_field="income_amount",
             conflicting_facts={"income_amount":{"currency_candidate":178000}})
    assert answer(t) and t.incoming["income_amount"]==178000


def test_currency_sentence_cannot_confirm_a_document():
    t = Turn(session_id=uuid4(), current_message="Yes, Indian rupees.", interactive=True,
             pending_field="document:marksheet")
    assert not answer(t) and not t.documents


@pytest.mark.parametrize("text",["390 out of 500","78 marks out of 100","seventy-eight percent",
                                 "athattar pratishat","athhattar percent"])
def test_roles(text):
    f = facts(f"My son is 16 years old, studies in Class 11, scored {text} in Class 10 and our annual income is ₹1,50,000.")
    assert [f[k] for k in ("age","education_level","previous_exam_level","marks_percentage",
                           "income_amount","income_owner")] == [16,"Class 11","Class 10",78,150000,"family"]


@pytest.mark.parametrize("bad",["88 out of 0","101 out of 100","-50 out of 100","8.5 CGPA","120%"])
def test_invalid_or_non_percent(bad):
    assert "marks_percentage" not in facts("My son scored "+bad)


@pytest.mark.parametrize("name",["Aae pramaan patra","Aay praman patra","Income ka certificate","Aay certificate"])
def test_document_scope(name):
    f = facts(f"Mere paas marksheet hai lekin {name} nahi hain.")
    assert f["document_states"]=={"marksheet":"available","income certificate":"missing"}
    assert "income_amount" not in f
    assert "document_states" not in facts("Mere dost aae hain.")


def test_no_borrowed_result(demo):
    async def run():
        t = await demo.run("local","My son is in Class 11.")
        t = await demo.run("local","She scored 98% in Class 10.",sid=t.session_id)
        assert "beneficiary" in t.conflicting_facts and "marks_percentage" not in t.collected_facts
    asyncio.run(run())


def test_progress_after_sqlite_restart(tmp_path, monkeypatch):
    monkeypatch.setattr(config,"PERSISTENCE_ENABLED",True)
    async def run():
        path = tmp_path/"synthetic.db"
        wf = Workflow(repository=SQLiteSessions(path))
        t = await wf.run("local", "My son is 16 years old. "+PARAGRAPH)
        await wf.save_progress("local", t.session_id,consent=True)
        restored = Workflow(repository=SQLiteSessions(path))
        info = await restored.resume("local", t.session_id)
        r = await restored.run("local","summary","en",t.session_id,revision=info.revision)
        assert r.collected_facts == t.collected_facts and r.collected_facts["age"]==16
    asyncio.run(run())


def test_mock_cannot_add_values():
    reply = SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(
        content=json.dumps(dict(intent="provide_information", income_amount=500))))])
    create = AsyncMock(return_value=reply)
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    asyncio.run(generate_reply(PARAGRAPH,"en",client=client))
    create.assert_not_called()
    result = asyncio.run(generate_reply("I want to understand my options.","en",client=client))
    create.assert_awaited_once()
    assert result.is_mock and result.analysis.income_amount is None


@pytest.mark.parametrize("first, second, expected", [
    ("My daughter is in college.", "Can I get a scholarship for her?", "knowledge_unavailable"),
    ("I need school support.", "Can you guarantee approval?", "authority_boundary"),
    ("My son is in Class 9.", "Please issue a passport.", "unsupported_request"),
    ("मेरी बेटी कक्षा 9 में है।", "क्या मंजूरी की गारंटी है?", "authority_boundary"),
    ("Meri beti college mein hai.", "Mujhe scholarship chahiye.", "knowledge_unavailable"),
    ("My child is in Class 8.", "Mujhe passport chahiye.", "unsupported_request"),
])
def test_boundaries_after_context(demo, first, second, expected):
    async def run():
        t = await demo.run("local", first)
        t = await demo.run("local", second, "hinglish", t.session_id)
        assert t.response_type == expected
        assert not t.selected_service_id and not t.document_checklist
    asyncio.run(run())


def test_income_then_support_and_foreign_owner(demo):
    async def run():
        t = await demo.run("local", "Our annual family income is ₹150000.")
        assert t.pending_field == "support" and not t.selected_service_id
        t = await demo.run("local", "School fees", sid=t.session_id)
        assert t.pending_field == "income_amount" and t.confirmation_fields
        t = await demo.run("local", "Yes", sid=t.session_id)
        assert t.selected_service_id.endswith("-a")
        t = await demo.run("local", "My father's income is ₹420000.", sid=t.session_id)
        assert t.collected_facts["income_amount"] == 150000
        assert t.conflicting_facts["income_amount"]["income_amount"] == 420000
        assert not t.selected_service_id
    asyncio.run(run())


def test_denial_then_receipt_and_uncertain_short_answer():
    assert facts("Mere paas income certificate nahi tha lekin ab mil gaya hai.")["document_states"] == {
        "income certificate": "available"}
    t = Turn(session_id=uuid4(),current_message="I am not sure whether I have it.",
             interactive=True,pending_field="document:income certificate")
    assert answer(t) and t.documents["income certificate"]=="unknown"


def test_unrelated_age_is_not_a_student_fact():
    async def run():
        wf = Workflow()
        t = await wf.run("local", "My income is unknown. I am 19 years old.")
        assert "age" not in t.collected_facts and "income_amount" not in t.collected_facts
        t = await wf.run("local", "My son is in Class 11.",sid=t.session_id)
        t = await wf.run("local", "He is 16 years old.",sid=t.session_id)
        assert t.collected_facts["age"]==16
    asyncio.run(run())
