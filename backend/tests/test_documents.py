"""All service-specific records here are fictional test data."""
import asyncio
import json
from collections import Counter
from contextlib import contextmanager
from itertools import product
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend import config
from backend.api.schemas import ChatResponse
from backend.documents.checklist import build_checklist
from backend.documents.readiness import indicator
from backend.documents.resolver import (get_conditional_documents, get_document_dependencies,
    get_exempt_documents, get_mandatory_documents, get_optional_documents, get_unresolved_documents)
from backend.documents.schemas import DocumentObservation
from backend.knowledge import graph_builder, graph_queries
from backend.knowledge.loader import KnowledgeUnavailableError, KnowledgePackValidationError, load_knowledge_pack
from backend.knowledge.schemas import ConditionExpression
from backend.main import app
from backend.policy.evaluator import evaluate_service_requirements
from backend.policy.schemas import Status, Truth
from evaluation.run_step15_document_demo import (A, FACTS, assess, cases, environment, fixture_pack,
                                                  perform, preview_data)
from evaluation.run_step15_evaluation import compare

B = "demo-student-support-b"
FULL = {f"doc-{name}": "available" for name in ("income", "identity", "bank", "marksheet", "admission")}


@pytest.fixture(autouse=True)
def demo():
    with environment():
        yield


def item(result, key):
    return next(i for i in result.items if i.document_id == "doc-" + key)


@contextmanager
def isolated(pack):
    graph = graph_builder.build_knowledge_graph(pack)
    with patch.object(graph_builder, "_cached", return_value=graph):
        yield graph


@pytest.mark.parametrize("case", cases(), ids=lambda c: c["name"])
def test_labeled_case(case):
    with environment(case["fixture"]):
        result = asyncio.run(perform(case))
        assert not compare(case, result, Counter())["failures"]
        metric = result[1].readiness.document_readiness
        assert 0 <= metric.numerator <= metric.denominator
        assert metric.percentage is None or 0 <= metric.percentage <= 100
        if metric.unresolved:
            assert metric.percentage is None
        assert "probability" not in result[1].model_dump_json()


def test_direct_scoped_dependencies_and_explanation():
    check = assess(FACTS, FULL)
    assert len(get_mandatory_documents(check)) == 5
    assert get_document_dependencies(A, "doc-income") == ["req-a-income"]
    assert get_document_dependencies(B, "doc-income") == ["req-b-income"]
    assert {d.document_id for d in get_conditional_documents(check)} == {"doc-admission", "doc-income"}
    assert not get_optional_documents(check)
    admission = item(check, "admission")
    assert admission.requirement_statuses["req-a-status"] == Status.HUMAN_REVIEW
    assert admission.explanation_code == "fulfilled"
    assert admission.applicable_when["value"] == "enrolled"
    ref = admission.evidence_references[0]
    assert ref.original_text == graph_queries.get_supporting_sources("document", "doc-admission")[0]["original_text"]
    assert ref.section_id and ref.page_number and ref.document_version
    assert check.readiness.information_completeness.numerator == 4
    assert check.readiness.document_status_completeness.percentage == 100


def test_all_unknown_information_indicators():
    check = assess({}, {})
    assert len(get_unresolved_documents(check)) == 5
    r = check.readiness
    assert r.document_readiness.unresolved == 2
    assert r.information_completeness.percentage == 0
    assert r.document_status_completeness.numerator == 0
    assert r.evidence_coverage.status == "provisional"
    assert indicator(0, 0, 0).status == "not_applicable"
    assert indicator(0, 0, 1).status == "not_assessed"
    with pytest.raises(ValueError):
        indicator(4, 3, 0)


def test_only_optional_documents_and_no_mandatory_denominator():
    pack = load_knowledge_pack("demo").pack
    for d in pack.documents:
        d.mandatory = False
    with isolated(pack):
        check = assess(FACTS, FULL)
        assert not get_mandatory_documents(check)
        assert len(get_optional_documents(check)) == 5
        assert check.readiness.document_readiness.percentage is None
        assert check.readiness.document_status_completeness.denominator == 5
        assert check.readiness.evidence_coverage.denominator == 5


def test_partial_waiver_duplicate_references_and_shared_requirements():
    pack = fixture_pack("waiver")
    marks = next(d for d in pack.documents if d.document_id == "doc-marksheet")
    marks.associated_requirement_ids.extend(["req-a-education", "req-a-education"])
    with isolated(pack):
        check = assess(dict(FACTS, waiver=True), FULL)
        assert len(check.items) == 5 and not get_exempt_documents(check)
        row = item(check, "marksheet")
        assert row.associated_requirement_ids == ["req-a-education", "req-a-marks"]
        assert row.requirement_statuses["req-a-marks"] == Status.NOT_APPLICABLE
        assert row.fulfilment_status == "SATISFIED_DIRECTLY"
        assert row.exceptions[0].condition["field"] == "waiver"


def test_independent_requirement_applicability():
    pack = load_knowledge_pack("demo").pack
    req = next(r for r in pack.requirements if r.requirement_id == "req-a-marks")
    req.applicable_when = ConditionExpression(field="include", operator="eq", value=True)
    with isolated(pack):
        unknown = assess(FACTS, FULL)
        assert item(unknown, "marksheet").missing_information == ["include"]
        assert unknown.readiness.information_completeness.unresolved == 1
        assert unknown.readiness.document_readiness.percentage is None
        assert item(assess(dict(FACTS, include=False), FULL), "marksheet").fulfilment_status == "NOT_APPLICABLE"


def test_no_substitution_from_another_service():
    check = assess(dict(FACTS, student_status="minor", academic_record_state="clear"),
                   {"doc-guardian-bank": "available", "doc-bank": "missing"}, B)
    row = item(check, "bank")
    assert not row.accepted_alternative_id and row.human_review_required
    assert not row.exception_ids


def test_multiple_direct_options_no_transitive_substitution():
    pack = load_knowledge_pack("demo").pack
    admission = next(d for d in pack.documents if d.document_id == "doc-admission")
    letter = next(d for d in pack.documents if d.document_id == "doc-enrollment-letter")
    other = letter.model_copy(deep=True, update={"document_id": "doc-extra"})
    pack.documents.append(other)
    for service in pack.services:
        service.document_ids.append("doc-extra")
    letter.alternative_document_ids.append("doc-extra")
    statuses = {"doc-admission": "missing", "doc-extra": "available"}
    with isolated(pack):
        assert not item(assess(FACTS, statuses), "admission").accepted_alternative_id
    admission.alternative_document_ids.append("doc-extra")
    with isolated(pack):
        check = assess(FACTS, statuses)
        assert item(check, "admission").accepted_alternative_id == "doc-extra"
        assert check.readiness.document_readiness.denominator == 5
        assert not item(assess(FACTS, {"doc-identity": "available"}), "admission").accepted_alternative_id
    other.alternative_document_ids.append("doc-admission")
    with pytest.raises(KnowledgePackValidationError):
        graph_builder.build_knowledge_graph(pack)


@pytest.mark.parametrize("damage", ["missing", "version", "text"])
def test_damaged_evidence_blocks_credit(monkeypatch, damage):
    original = graph_queries.trace_evidence

    def trace(service, kind, key):
        result = original(service, kind, key)
        if key == "doc-income":
            if damage == "missing":
                result["sources"] = []
            elif damage == "version":
                result["sources"][0]["document_version"] = "mismatch"
            else:
                result["sources"][0]["original_text"] = ""
        return result

    with isolated(load_knowledge_pack("demo").pack):
        monkeypatch.setattr(graph_queries, "trace_evidence", trace)
        check = assess(FACTS, FULL)
        assert item(check, "income").human_review_required
        assert check.readiness.evidence_coverage.percentage == 80
        assert check.readiness.document_readiness.percentage == 80


def test_all_original_substitute_pairs():
    states = ["unknown", "pending", "expired", "missing", "available"]
    for primary, substitute in product(states, repeat=2):
        check = assess(FACTS, {**FULL, "doc-admission": primary, "doc-enrollment-letter": substitute})
        row = item(check, "admission")
        assert row.citizen_reported_status == primary
        assert bool(row.accepted_alternative_id) == (primary != "available" and substitute == "available")
        assert check.readiness.document_readiness.denominator == 5
        assert check.readiness.document_readiness.numerator == 4 + ("available" in (primary, substitute))


def test_unapproved_and_stale_report_rejected(monkeypatch):
    report = evaluate_service_requirements(A, FACTS, development=True)
    with pytest.raises(KnowledgeUnavailableError):
        build_checklist(report, FACTS, [])
    report.requirements[0].knowledge_version = "old"
    with pytest.raises(KnowledgeUnavailableError):
        build_checklist(report, FACTS, [], development=True)
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "approved")
    with pytest.raises(KnowledgeUnavailableError):
        build_checklist(report, FACTS, [])
    with pytest.raises(ValueError):
        DocumentObservation(document_id="doc-income", citizen_reported_status="verified")


def test_public_chat_contract_and_no_fictional_preview():
    with TestClient(app) as client:
        response = client.post("/api/v1/chat", json={"message": "Which documents do I need?",
                               "language": "en", "development": True, "service_id": A})
        assert response.status_code == 200
        assert response.json().keys() == ChatResponse.model_fields.keys()
        assert not any(k in response.text for k in [A, "src-documents", "FICTIONAL", "doc-income"])


def test_static_preview_matches_backend():
    preview = Path(__file__).parents[2] / "frontend/src/dev/documentExamples.json"
    assert json.loads(preview.read_text(encoding="utf-8")) == preview_data()


def test_exception_only_cycle_rejected():
    pack = load_knowledge_pack("demo").pack
    guardian = next(d for d in pack.documents if d.document_id == "doc-guardian-bank")
    bank = next(d for d in pack.documents if d.document_id == "doc-bank")
    bank.alternative_document_ids.clear()
    guardian.alternative_document_ids.append("doc-bank")
    with isolated(pack), pytest.raises(KnowledgeUnavailableError):
        assess(FACTS, FULL)


def test_same_scope_mandatory_substitute_is_one_task():
    pack = load_knowledge_pack("demo").pack
    letter = next(d for d in pack.documents if d.document_id == "doc-enrollment-letter")
    letter.mandatory = True
    with isolated(pack):
        result = assess(FACTS, {**FULL, "doc-enrollment-letter": "available"})
        assert result.readiness.document_readiness.denominator == 5


def test_missing_alternative_source_blocks_substitution(monkeypatch):
    trace = graph_queries.trace_evidence

    def broken(service, kind, key):
        result = trace(service, kind, key)
        if key == "doc-enrollment-letter":
            result["sources"].clear()
        return result

    with isolated(load_knowledge_pack("demo").pack):
        monkeypatch.setattr(graph_queries, "trace_evidence", broken)
        result = assess(FACTS, {**FULL, "doc-admission": "missing", "doc-enrollment-letter": "available"})
        assert not item(result, "admission").accepted_alternative_id
        assert result.primary_action.code == "review"


def test_injected_exception_target_rejected():
    report = evaluate_service_requirements(A, dict(FACTS, student_status="minor"), development=True)
    report.exceptions[0].alternative_document_ids = ["doc-identity"]
    with pytest.raises(KnowledgeUnavailableError):
        build_checklist(report, FACTS, [], development=True)
