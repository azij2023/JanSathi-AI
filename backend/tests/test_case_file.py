from unittest.mock import patch

import pytest

from backend.knowledge import graph_queries
from backend.knowledge.loader import KnowledgeUnavailableError
from backend.reports.builder import build_case_file
from backend.reports.schemas import CaseFile
from backend.reports.validation import validate_case_file
from backend.workflow.documents import checklist_for_state
from backend.policy.evaluator import evaluate_service_requirements
from evaluation.run_step17_report_demo import (environment, sample, scenario, update_documents, get_candidate_documents)


@pytest.fixture(autouse=True)
def fictional():
    with environment():
        yield


@pytest.mark.parametrize("language,heading,phrase", [
    ("en", "MOCK APPLICATION — NOT SUBMITTED", "needs human review"),
    ("hi", "नमूना आवेदन — जमा नहीं किया गया है", "मानव समीक्षा"),
    ("hinglish", "Sample Application — Submit nahi kiya gaya hai", "human review"),
])
def test_mock(language, heading, phrase):
    state = scenario("b")
    report = sample(state, language)
    assert sample(state, language) == report
    assert CaseFile.model_validate_json(report.model_dump_json()).metadata == report.metadata
    assert report.metadata.report_schema_version == "1.0"
    assert report.mock_application.heading == heading and report.mock_application.submitted is False
    assert report.mock_application.fields["income_amount"] == 350000
    assert report.mock_application.pending_review == report.referral.reasons
    assert phrase in report.requirements[0].explanation
    assert report.mock_application.warning == report.metadata.warning
    assert report.metadata.service_name in report.spoken_summary
    assert report.primary_action.label in report.spoken_summary and "[S" not in report.spoken_summary
    assert "₹3,00,001" in report.requirements[1].condition
    assert report.readiness.document_readiness.percentage == 100
    assert report.requirements[0].assessment_status == report.requirements[-1].assessment_status == "HUMAN_REVIEW"


def test_authorized_review_and_ambiguous_academic_record():
    report = sample(scenario("b", facts={"academic_record_state": "ambiguous"}))
    assert report.applicable_exceptions[0].exception_id == "exception-unclear-record"
    assert report.requirements[2].assessment_status == report.checklist[-1].fulfilment_status == "HUMAN_REVIEW"
    assert report.primary_action.code == "review"
    assert report.referral.destination is None and not report.mock_application
    assert "Academic marksheet" in report.referral.reasons


@pytest.mark.parametrize("status", ["missing", "unknown", "pending", "expired"])
def test_observation_status_and_speech(status):
    report = sample(scenario(documents={"identity": status}))
    assert report.checklist[2].citizen_reported_status == status
    assert report.checklist[2].fulfilment_status == status.upper()
    assert report.readiness.document_readiness.numerator == 4
    assert report.primary_action.code == ("ask" if status == "unknown" else status)
    assert "Identity proof" in report.spoken_summary
    assert bool("Missing documents" in report.spoken_summary) == (status == "missing")


def test_same_session_changed_facts_and_documents_reassessed():
    state = scenario(facts={"marks_percentage": 60}, documents={"income": "missing"})
    first = sample(state)
    assert first.primary_action.code == "review"
    state.turn_id += 1
    state.collected_facts.update(marks_percentage=77, income_amount=450000)
    update_documents(state, {"income": "available"})
    second = sample(state)
    assert second.metadata.report_revision == first.metadata.report_revision + 1
    assert first.metadata.case_reference == second.metadata.case_reference
    assert first.metadata.report_id != second.metadata.report_id
    assert second.requirements[1].assessment_status == "APPEARS_UNSATISFIED"
    assert second.requirements[2].assessment_status == "APPEARS_SATISFIED"
    assert second.readiness.document_readiness.numerator == 5
    state.selected_service_id = state.selected_service_id[:-1] + "b"
    state.collected_facts["academic_record_state"] = "clear"
    assert sample(state).mock_application


def test_alternative_and_exemption():
    report = sample(scenario(documents={"admission": "missing", "enrollment-letter": "available"}))
    assert report.checklist[0].accepted_alternative_id == "doc-enrollment-letter"
    assert report.checklist[0].citizen_reported_status == "missing"
    assert report.readiness.document_readiness.denominator == report.readiness.document_readiness.numerator == 5
    assert "Missing documents" not in report.spoken_summary
    with environment("waiver"):
        report = sample(scenario(facts={"waiver": True}))
        assert report.readiness.exempt_count == 1
        assert report.checklist[-1].fulfilment_status == "EXEMPT"
        assert report.requirements[2].assessment_status == "NOT_APPLICABLE"
        assert report.applicable_exceptions[0].sources and report.readiness.document_readiness.denominator == 4


def test_missing_and_approximate_and_conflicting_facts():
    state = scenario(facts={"student_status": None, "income_approximate": True})
    case = sample(state)
    assert case.missing_information == ["student_status"]
    assert next(f for f in case.citizen_information if f.field == "income_amount").status == "approximate"
    assert case.readiness.document_readiness.unresolved and case.readiness.document_readiness.percentage is None
    assert case.metadata.assessment_status == "provisional"
    state.conflicting_facts["marks_percentage"] = {"marks_percentage": 64}
    case = sample(state)
    assert case.conflicting_information == ["marks_percentage"]
    assert case.requirements[2].assessment_status == "CLARIFICATION_REQUIRED"
    assert case.primary_action.code == "clarify"
    state.conflicting_facts.clear()
    assert not sample(state).conflicting_information


def test_reconcile_and_reject_tampering():
    state = scenario()
    policy = evaluate_service_requirements(state.selected_service_id, state.collected_facts, development=True)
    checklist = checklist_for_state(state, policy, set(), get_candidate_documents(state.selected_service_id), development=True)
    state.document_checklist = checklist.model_copy(deep=True)
    state.document_checklist.readiness.document_readiness.numerator = 0
    case = sample(state)
    assert case.readiness == checklist.readiness
    case.readiness.document_readiness.numerator = 2
    with pytest.raises(ValueError, match="mismatch"):
        validate_case_file(case, state, state.turn_id, policy, checklist)


def test_sources_numbered_and_exact_across_languages():
    state = scenario()
    report = sample(state)
    assert report.evidence == sample(state, "hi").evidence
    assert len(set(s.source_id for s in report.evidence)) == len(report.evidence)
    for index, source in enumerate(report.evidence, 1):
        raw = graph_queries.get_node_summary("source", source.source_id)
        assert source.reference == f"S{index}" and source.fictional
        assert all(raw[k] == v for k, v in source.model_dump(exclude={"reference"}).items())
    index = {s.reference: s.source_id for s in report.evidence}
    assert {index[k] for k in report.requirements[1].sources} == {"src-rule-a", "src-facts"}


@pytest.mark.parametrize("broken", ["version", "pack", "source", "unavailable", "pathway"])
def test_fail_closed(broken):
    state = scenario()
    if broken == "version":
        state.knowledge_pack_version = "old"
    if broken == "pack":
        state.knowledge_pack_id += "-other"
    if broken == "pathway":
        state.selected_service_id = "absent"
    original = graph_queries.trace_evidence

    def trace(*args):
        if broken == "unavailable":
            raise KnowledgeUnavailableError("missing pack")
        result = original(*args)
        if broken == "source":
            result["sources"][0]["document_version"] = "stale"
        return result

    with patch.object(graph_queries, "trace_evidence", trace):
        report = sample(state)
    assert report.limitation and report.metadata.assessment_status == "not_assessed"
    assert not report.readiness and not report.evidence and not report.requirements and not report.mock_application
    assert "DEMONSTRATION ONLY" in report.metadata.warning


def test_normal_mode_no_fictional_assessment_or_private_identifiers():
    state = scenario()
    state.collected_facts["private_note"] = "secret"
    state.pending_question = "secret"
    state.document_statuses["secret"] = "available"
    report = build_case_file(state)
    assert report.metadata.service_id is None and report.readiness is None and not report.metadata.fictional
    text = report.model_dump_json()
    for term in (str(state.session_id), "secret", "demo-student", "src-", "session_id", "approval probability",
                 "approved for", "officially eligible", "document authenticated"):
        assert term not in text


def test_optional_only_checklist_keeps_zero_denominator():
    state = scenario()
    candidates = get_candidate_documents(state.selected_service_id)
    for doc in candidates.values():
        doc["mandatory"] = False
    with patch("backend.documents.checklist.get_candidate_documents", return_value=candidates):
        case = sample(state)
    assert case.checklist and not any(d.mandatory for d in case.checklist)
    indicator = case.readiness.document_readiness
    assert indicator.denominator == 0 and indicator.percentage is None
    assert indicator.status == "not_applicable"
