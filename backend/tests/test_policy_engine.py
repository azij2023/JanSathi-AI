import asyncio
from decimal import Decimal

import pytest

from backend import config
from backend.knowledge import graph_queries as q
from backend.knowledge.loader import KnowledgeUnavailableError
from backend.policy import evaluator as ev
from backend.policy.dependencies import dependencies
from backend.policy.exceptions import evaluate_exception, effective_status
from backend.policy.explanations import explain
from backend.policy.schemas import Status as S, Truth as T
from backend.workflow.service import Workflow

A, B = ("demo-student-support-" + suffix for suffix in "ab")


@pytest.fixture(autouse=True)
def demo(monkeypatch):
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)
    monkeypatch.setattr(config, "GROQ_API_KEY", None)


def service(facts, sid=A, **kw):
    return ev.evaluate_service_requirements(sid, facts, development=True, **kw)


def test_differences_and_evidence():
    result = service({"annual_family_income": Decimal("300000.01"), "previous_marks": 65})
    _, income, marks, _ = result.requirements
    assert sum(result.summary.counts.values()) == result.summary.total == 4
    assert income.rules[0].difference == Decimal("0.01")
    assert marks.rules[0].difference == -5 and marks.rules[0].difference_unit == "percentage_points"
    assert {r.source_id for r in marks.evidence_references} == {"src-facts", "src-rule-a"}
    assert q.trace_evidence(A, "rule", marks.rule_ids[0])["sources"][0]["page_number"] == 4
    assert ev.get_requirement_evidence(A, marks.requirement_id)["status"] == "available"
    assert service({"annual_family_income": 300000}).requirements[1].rules[0].difference == 0
    assert service({"annual_family_income": 100}).requirements[1].rules[0].difference is None


@pytest.mark.parametrize("change", [{"income_owner": "personal"}, {"income_approximate": True},
                                    {"income_period": None}, {"income_amount": -1},
                                    {"income_amount": True}, {"income_amount": float("inf")},
                                    {"annual_family_income_unit": "USD"}])
def test_scope(change):
    f = dict(income_amount=150000, income_period="annual", income_owner="family")
    r = service(f | change).requirements[1]
    assert r.assessment_status == S.CLARIFICATION_REQUIRED and r.rules[0].difference is None


def test_conversion():
    facts = dict(income_amount=25000, income_period="monthly", income_owner="family")
    assert service(facts).requirements[1].assessment_status == S.CLARIFICATION_REQUIRED
    r = service(facts | {"conversion_confirmed": True}).requirements[1]
    assert r.citizen_value == 25000 and r.normalized_value == 300000
    assert r.rules[0].conversion and r.assessment_status == S.APPEARS_SATISFIED
    assert service({"annual_family_income": "ढाई लाख"}).requirements[1].normalized_value == 250000


def test_ambiguity_and_composition():
    req = q.get_service_requirements(A)[2]
    rule = q.get_requirement_rules(req["requirement_id"])[0]
    second = dict(rule, operator="lt", expected_value=80)
    for mode, expected in [(None, S.HUMAN_REVIEW), ("all", S.APPEARS_UNSATISFIED), ("any", S.APPEARS_SATISFIED)]:
        assert ev._base(dict(req, rule_combination=mode), [rule, second], {"previous_marks": 90}, set())[3] == expected
    expr = dict(field="listed", operator="eq", value=True)
    conditional = dict(req, applicable_when=expr)
    assert ev._base(conditional, [rule], {"listed": False}, ())[3] == S.NOT_APPLICABLE
    assert ev._base(conditional, [rule], {}, ())[3] == S.INFORMATION_MISSING
    assert ev._base(conditional, [rule], {}, ())[1] == []


def test_exceptions():
    r = service({"previous_marks": 86, "academic_record_state": "ambiguous"}, B).requirements[2]
    assert r.original_status == S.APPEARS_SATISFIED and r.assessment_status == S.HUMAN_REVIEW
    r = service({"previous_marks": 86}, B).requirements[2]
    assert r.missing_fields == ["academic_record_state"] and r.assessment_status == S.INFORMATION_MISSING
    a = service({"student_status": "minor"})
    assert a.exceptions[0].alternative_document_ids == ["doc-guardian-bank"]
    assert a.requirements[3].assessment_status == S.HUMAN_REVIEW
    fixture = dict(exception_id="fixture", affected_requirement_ids=["test"], effect="exempt",
                   condition=dict(field="flag", operator="eq", value=True))
    active = evaluate_exception(fixture, {"flag": True})
    inactive = evaluate_exception(fixture, {"flag": False})
    assert effective_status(S.APPEARS_UNSATISFIED, [active])[0] == S.NOT_APPLICABLE
    assert effective_status(S.APPEARS_UNSATISFIED, [inactive])[0] == S.APPEARS_UNSATISFIED
    assert effective_status(S.APPEARS_UNSATISFIED, [active, active])[0] == S.HUMAN_REVIEW
    active.alternative_document_ids = ["ambiguous"]
    assert effective_status(S.APPEARS_UNSATISFIED, [active])[0] == S.HUMAN_REVIEW


@pytest.mark.parametrize("sources", [[], ["not-a-source"], ["src-rule-b"]])
def test_broken_evidence(sources):
    req = q.get_service_requirements(A)[2]
    rule = q.get_requirement_rules(req["requirement_id"])[0]
    rule["source_ids"] = sources
    r = ev.evaluate_requirement(req, [rule], {"previous_marks": 85})
    assert r.assessment_status == S.HUMAN_REVIEW


def test_dependency_map_and_localization():
    index = dependencies(A)
    assert "rule:rule-a-income-band" in index["income_owner"]
    assert "exception:exception-minor-bank-proof" in index["student_status"]
    assert "document:doc-income" in index["income_amount"]
    for lang in ("hi", "en", "hinglish"):
        assert len({explain(status, lang) for status in S}) == 6


def test_unavailable(monkeypatch):
    with pytest.raises(KnowledgeUnavailableError):
        ev.evaluate_service_requirements(A, {})
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "approved")
    with pytest.raises(KnowledgeUnavailableError):
        ev.evaluate_service_requirements(A, {})


def test_correction_and_isolation():
    async def run():
        w = Workflow(development=True)
        a = await w.run("one", "My son is in Class 11 and scored 60 percent.", service_id=A)
        b = await w.run("one", "Actually I scored 78 percent.", sid=a.session_id)
        assert a.requirement_assessments[2].assessment_status == S.APPEARS_UNSATISFIED
        assert b.requirement_assessments[2].assessment_status == S.APPEARS_SATISFIED
        assert b.collected_facts["education_level"] == "Class 11"
        assert "assess" in b.nodes and len(b.nodes) <= 8
        other = await w.run("two", "Hello")
        assert not other.requirement_assessments
        w.memory.entries[b.session_id].state.knowledge_pack_version = "expired"
        reset = await w.run("one", "Hello", sid=b.session_id)
        assert not reset.requirement_assessments and not reset.collected_facts
        public = await Workflow().run("citizen", "I need help with a scholarship")
        assert not public.assessment_evidence_ids and "demo" not in public.assistant_response.lower()
    asyncio.run(run())


def test_monthly_confirmation():
    async def run():
        w = Workflow(development=True)
        a = await w.run("one", "My son is in Class 11. Our monthly family income is 20000.", service_id=A)
        assert a.clarification_reason == "confirm_conversion"
        b = await w.run("one", "yes", sid=a.session_id)
        assert b.requirement_assessments[1].normalized_value == 240000
        assert b.collected_facts["income_period"] == "monthly"
    asyncio.run(run())


@pytest.mark.parametrize("facts,index", [
    ({"previous_marks": "0.0007 lakh"}, 2), ({"previous_marks": "₹80"}, 2),
    ({"annual_family_income": "70%"}, 1), ({"marks_percentage": 80, "marks_percentage_unit": "INR"}, 2),
])
def test_incompatible_units(facts, index):
    r = service(facts).requirements[index]
    assert r.assessment_status == S.CLARIFICATION_REQUIRED and r.rules[0].difference is None


def test_exact_income_after_approximation():
    async def run():
        w = Workflow(development=True)
        first = await w.run("one", "My son is in Class 11. Our annual family income is approximately 300000.", service_id=A)
        assert first.clarification_reason == "exact_income"
        assert first.requirement_assessments[1].assessment_status == S.CLARIFICATION_REQUIRED
        final = await w.run("one", "300001", sid=first.session_id)
        assert final.requirement_assessments[1].assessment_status == S.APPEARS_UNSATISFIED
        assert not final.collected_facts["income_approximate"]
    asyncio.run(run())
