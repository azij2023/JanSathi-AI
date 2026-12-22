"""Synthetic-only regression probes for the public and isolated workflow."""
import asyncio

import pytest

from backend import config
from backend.database.session_repository import SQLiteSessions
from backend.intelligence.deterministic_extraction import extract_deterministic_facts as extract
from backend.intelligence.normalization import normalize_income_details, income_amount_mentions
from backend.policy.conditions import evaluate_condition
from backend.policy.evaluator import evaluate_rule
from backend.policy.schemas import Truth
from backend.reports.service import get_case_report
from backend.workflow.service import Workflow


def chat(*messages, lang="en", demo=False):
    async def run():
        workflow = Workflow(development=demo)
        turns = []
        for msg in messages:
            t = await workflow.run("synthetic", msg, lang, turns[-1].session_id if turns else None)
            assert len(t.nodes) <= 8
            turns.append(t)
        return turns
    return asyncio.run(run())


@pytest.mark.parametrize("message,kind", [
    ("I want to score 60% in my examination.", "target"),
    ("मैं 80 प्रतिशत अंक लाना चाहता हूँ।", "target"),
    ("Mujhe 80 percent lana hai.", "target"),
    ("I expect to score 78%.", "expected"),
    ("मुझे 72% की उम्मीद है।", "expected"),
    ("Predicted marks 61% hain.", "predicted"),
    ("मेरी उपस्थिति 75 प्रतिशत है।", "attendance"),
    ("Meri attendance 75 percent hai.", "attendance"),
    ("Can I get a 60% scholarship?", "scholarship"),
    ("Can I get a 30% fee concession?", "fee_concession"),
    ("The minimum requirement is 70%.", "threshold"),
    ("I got 20% discount.", "other"),
    ("I didn't score 70%.", "ambiguous"),
    ("I scored 123%.", "invalid"),
])
def test_non_results_never_become_facts(message, kind):
    first, second = chat(message, "Yes")
    assert first.percentages[0].kind == kind
    assert first.percentages[0].expression in message
    assert "marks_percentage" not in second.collected_facts
    assert not second.confirmed_facts
    assert "percentages" not in first.snapshot().model_dump()


@pytest.mark.parametrize("message", [
    "I got 65% and want to score 85% next year.",
    "मुझे 65 प्रतिशत अंक मिले और मेरा लक्ष्य 85 प्रतिशत है।",
    "Mere 65 percent aaye aur mujhe 85 percent lana hai.",
])
def test_multi_percentage(message):
    data = extract(message)
    assert [p.kind for p in data.percentages] == ["achieved", "target"]
    assert data.fields["marks_percentage"].value == 65
    assert "85" not in data.fields["marks_percentage"].expression
    assert not data.conflicts


@pytest.mark.parametrize("message,person,current,exam,score", [
    ("My son is studying in Class 11 and scored 78% in Class 10.", "son", 11, 10, 78),
    ("मेरी बेटी बारहवीं में पढ़ती है और उसने ग्यारहवीं में 82 प्रतिशत अंक प्राप्त किए थे।", "daughter", 12, 11, 82),
    ("Mera beta 11th mein hai aur 10th mein 78 percent aaye the.", "son", 11, 10, 78),
])
def test_current_and_exam(message, person, current, exam, score):
    t, = chat(message)
    assert t.collected_facts == dict(beneficiary=person, education_level=f"Class {current}",
        previous_exam_level=f"Class {exam}", marks_percentage=score, marks_context="previous")
    assert not t.conflicting_facts and not t.confirmed_facts


@pytest.mark.parametrize("degree", ["BSc", "MSc", "BTech", "MTech", "BA", "MA", "BCom", "MCom",
                                    "Diploma", "Bachelor", "Master"])
def test_degrees_and_years(degree):
    t, = chat(f"I am enrolled in {degree}, 2nd year, semester 4.")
    assert t.collected_facts == dict(beneficiary="self", course=degree, semester=4,
                                     academic_year="second", student_status="enrolled")


@pytest.mark.parametrize("message,stage,year", [
    ("I am a first-year undergraduate.", "undergraduate", "first"),
    ("मैं विश्वविद्यालय के अंतिम वर्ष में पढ़ती हूँ।", "university", "final"),
    ("Main postgraduate third year mein hoon.", "postgraduate", "third"),
    ("मैं कॉलेज के दूसरे वर्ष में हूँ।", "college", "second"),
])
def test_stage_without_degree(message, stage, year):
    t, = chat(message)
    assert t.collected_facts == {"beneficiary": "self", "academic_year": year, "education_stage": stage}


@pytest.mark.parametrize("message", [
    "My income is unknown. I got 78 percent.", "Income 76.5%", "Income ७८ प्रतिशत",
    "My income is unknown, semester 3", "Income certificate no. 123456",
    "Income in 2024-25", "Income unknown, DOB 10/12/2001", "Income unknown, age 16",
    "Income unknown, exam score 590", "Income class 12", "Income phone 0000000000",
    "Income ₹15000 fees", "Income missing and rent is 15500",
])
def test_numeric_boundaries(message):
    assert not income_amount_mentions(message)


@pytest.mark.parametrize("expression,amount", [
    ("₹1,50,000", 150000), ("150000 rupees", 150000), ("1.5 lakh", 150000),
    ("One lakh fifty thousand", 150000), ("Dedh lakh", 150000), ("डेढ़ लाख", 150000),
    ("१,५०,०००", 150000), ("2.5 lakhs", 250000), ("ढाई लाख", 250000),
])
def test_money(expression, amount):
    value = normalize_income_details(f"Family income {expression}. Marks 78 percent.")
    assert (value.amount, value.owner, value.period) == (amount, "family", None)


def test_income_scope_and_correction():
    assert normalize_income_details("My income is 3 lakh annually").period == "annual"
    monthly = normalize_income_details("My income is 25000 per month. Last year I got 75%.")
    assert (monthly.amount, monthly.period, monthly.owner) == (25000, "monthly", "personal")
    assert not normalize_income_details("My income is 150000 or 200000.")
    t, = chat("मेरी आय डेढ़ लाख नहीं, तीन लाख है।")
    assert t.collected_facts == {"income_amount": 300000, "income_owner": "personal"}


@pytest.mark.parametrize("message,expected", [
    ("I cannot afford my daughter's school fees.", "education_financial_assistance"),
    ("मेरे बेटे की पढ़ाई का खर्च उठाना मुश्किल है।", "education_financial_assistance"),
    ("Mujhe scholarship ke liye kya documents chahiye?", "document_inquiry"),
    ("Can I get assistance for my college fees?", "education_financial_assistance"),
    ("My son studies in Class 11. Our income is ₹1,50,000 annually. What financial support can he receive?",
     "education_financial_assistance"),
    ("Please approve my scholarship application.", "official_approval_request"),
    ("What is the deadline for a college scholarship?", "unsupported_request"),
])
def test_public_boundaries(message, expected):
    t, = chat(message)
    assert t.current_intent == expected
    assert not t.selected_service_id and not t.retrieved_source_ids and not t.document_checklist
    assert not {"assess", "retrieve"}.intersection(t.nodes)


@pytest.mark.parametrize("yes", ["Yes", "Correct", "हाँ", "सही है", "Haan", "Sahi hai"])
def test_scoped_confirmation_and_correction(yes):
    first, second, third = chat("My family income is ₹1,50,000 and I scored 78% in my previous exam.",
                                yes, "No, I meant 68%, not 78%.")
    assert not first.confirmed_facts
    assert second.confirmed_facts == {"marks_percentage"}
    assert third.collected_facts["marks_percentage"] == 68 and not third.confirmed_facts
    assert third.collected_facts["marks_context"] == "previous"
    assert third.fact_provenance["marks_percentage"] == 3
    assert ("marks_percentage", 78, 68, 3) in third.correction_history


def test_contextual_answers_and_expiry():
    first, repeat, actual, last = chat("60%", "Yes", "actual marks", "Correct")
    assert first.clarification_required and not repeat.confirmed_facts and not repeat.collected_facts
    assert actual.collected_facts["marks_percentage"] == 60 and not actual.confirmed_facts
    assert last.confirmed_facts == {"marks_percentage"}
    assert not chat("60%", "target")[-1].collected_facts
    assert not chat("I scored 77%.", "Hello", "Yes")[-1].confirmed_facts
    assert not chat("I scored 77%.", "Which documents are needed?", "हाँ")[-1].confirmed_facts


def test_genuine_conflict_and_grade_correction():
    first, second = chat("My son is in class 9 and class 10.", "10")
    assert "education_level" in first.conflicting_facts and first.clarification_required
    assert second.collected_facts["education_level"] == "Class 10" and not second.conflicting_facts
    t = chat("Mera beta class 11 mein hai.", "Nahi, mera beta 12th mein hai, 11th mein nahi.")[-1]
    assert t.collected_facts["education_level"] == "Class 12" and not t.conflicting_facts
    assert "marks_percentage" in chat("My marks were 77% or 84%.")[0].conflicting_facts


def test_person_ambiguity():
    for msg in ("My son and my daughter are in Class 7.", "My son is in Class 8. I scored 92%.",
                "मेरा बेटा और मेरी बेटी दसवीं में हैं।"):
        t, = chat(msg)
        assert t.clarification_required and "beneficiary" in t.conflicting_facts and not t.collected_facts
    t = chat("My son is in class 8", "I scored 92%.")[-1]
    assert t.clarification_required and t.collected_facts["marks_context"] == "unattributed"


def test_previous_marks_gate():
    rule = dict(field="previous_marks", operator="gte", expected_value=65, unit="percent", rule_id="example")
    for context in ("reported", "target", "achieved", "unattributed"):
        assert evaluate_rule(rule, dict(marks_context=context, marks_percentage=80)).truth == Truth.UNKNOWN
        condition = dict(field="previous_marks", operator="gte", value=65)
        assert evaluate_condition(condition, dict(marks_context=context, marks_percentage=80)).truth == Truth.UNKNOWN
    assert evaluate_rule(rule, dict(marks_context="previous", marks_percentage=80)).truth == Truth.TRUE


def test_correction_of_meaning_retracts_confirmed_result():
    t = chat("I scored 70% in Class 9.", "Yes", "Actually 70% is my target.")[-1]
    assert not t.collected_facts and not t.confirmed_facts
    assert not t.fact_provenance and not t.confirmation_fields


def test_explicit_inquiry_after_past_result():
    t, = chat("I got 72%. What scholarships are available?")
    assert t.current_intent == "education_financial_assistance"
    assert t.collected_facts["marks_percentage"] == 72


def test_non_adjacent_grade_needs_context():
    t, = chat("My son is in class 11 and scored 68% in class 8.")
    assert t.pending_field == "exam_context" and t.collected_facts["marks_context"] == "reported"
    assert not t.confirmed_facts


@pytest.mark.parametrize("lang", ["hi", "en", "hinglish"])
def test_no_college_pathway(lang, monkeypatch):
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    for dev in (False, True):
        t, = chat("I am a final-year college student with 60% marks. What scholarships are available?",
                  lang=lang, demo=dev)
        assert t.response_type == "knowledge_unavailable"
        assert "college" in t.assistant_response.lower() or "कॉलेज" in t.assistant_response
        assert not t.selected_service_id and not t.candidate_service_ids and "course" not in t.collected_facts


def test_resume_and_report(tmp_path):
    async def run():
        store = SQLiteSessions(tmp_path / "synthetic.db")
        w = Workflow(repository=store)
        first = await w.run("owner", "I am a final-year college student in BSc.")
        second = await w.run("owner", "65%", sid=first.session_id)
        await w.save_progress("owner", second.session_id, consent=True)
        w = Workflow(repository=SQLiteSessions(store.path))
        resume = await w.resume("owner", first.session_id)
        assert "65%" in resume.question
        result = await w.run("owner", "previous exam", sid=first.session_id, revision=resume.revision)
        assert result.collected_facts["marks_context"] == "previous"
        assert result.collected_facts["course"] == "BSc"
        other = await w.run("other", "Hello")
        assert not other.collected_facts
        fresh = await w.run("synthetic", "I scored 64% in Class 10.")
        report = await get_case_report(w, "synthetic", fresh.session_id, "en")
        assert {v.field: v.status for v in report.citizen_information} == {
            "previous_exam_level": "self_reported", "marks_percentage": "self_reported"}
        assert not report.requirements and not report.readiness
    asyncio.run(run())
