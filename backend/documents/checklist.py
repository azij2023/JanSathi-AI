"""No transport, persistence, retrieval ranking or provider dependency."""
from backend.knowledge import graph_queries as graph
from backend.knowledge.graph_builder import _shared
from backend.knowledge.loader import KnowledgeUnavailableError
from backend.policy.exceptions import exception_effect
from backend.policy.conditions import FIELD
from backend.policy.schemas import Truth as T
from .alternatives import resolve_alternative_fulfilment
from .applicability import evaluate_document_applicability
from .explanations import explain
from .readiness import calculate_readiness
from .recommendations import recommend_document_action
from .resolver import get_candidate_documents, resolve_document_obligations
from .schemas import DocumentAssessment, DocumentChecklist, DocumentObservation


def assess_document_status(obligation, report, candidates, observations, facts, conflicts):
    key = obligation.document_id
    obs = observations.get(key) or DocumentObservation(document_id=key, citizen_reported_status="unknown")
    app = evaluate_document_applicability(obligation, report, facts, conflicts)
    alternatives, substitute = resolve_alternative_fulfilment(
        obligation, app, candidates, observations, facts, conflicts)
    accepted = None
    if app.human_review_required:
        outcome = "HUMAN_REVIEW"
    elif app.exempt:
        outcome = "EXEMPT"
    elif app.applicability_status == T.FALSE:
        outcome = "NOT_APPLICABLE"
    elif app.clarification_required or obs.conflicting_status:
        app.clarification_required = True
        outcome = "CLARIFICATION_REQUIRED"
    elif obs.citizen_reported_status == "available":
        outcome = "SATISFIED_DIRECTLY"
    elif substitute:
        accepted = substitute
        outcome = "SATISFIED_BY_ALTERNATIVE"
    elif any(a.human_review_required for a in alternatives):
        app.human_review_required = True
        outcome = "HUMAN_REVIEW"
    else:
        app.missing_information = sorted({f for a in alternatives if a.applicability_status == T.UNKNOWN
                                          and a.citizen_reported_status != "missing" for f in a.missing_information})
        outcome = obs.citizen_reported_status.upper()
    explanation = explain(obligation, app, outcome, accepted)
    direct = {r.direct_for for r in obligation.evidence_references}
    expected = {"document:" + key, *("requirement:" + r for r in obligation.associated_requirement_ids),
                *("exception:" + e for e in app.exception_ids)}
    explanation["explanation_parameters"]["evidence_complete"] = (
        expected <= direct and all(a.evidence_references for a in alternatives))
    return DocumentAssessment(**obligation.model_dump(), **app.model_dump(), **obs.model_dump(exclude={"document_id"}),
        alternatives=alternatives, accepted_alternative_id=accepted, fulfilment_status=outcome, **explanation)


def build_checklist(report, facts, observations, *, conflicts=(), deferred=(), development=False):
    meta = _shared().graph
    if meta["knowledge_mode"] != ("demo" if development else "approved") or meta["fictional"] != development:
        raise KnowledgeUnavailableError("No permitted document pack")
    service = report.service_id
    requirements = graph.get_service_requirements(service)
    rules = {e["exception_id"]: e for e in graph.get_service_exceptions(service)}
    if not requirements or {r["requirement_id"] for r in requirements} != {
        r.requirement_id for r in report.requirements
    } or rules.keys() != {
        e.exception_id for e in report.exceptions
    }:
        raise KnowledgeUnavailableError("Incomplete policy scope")
    for exception in report.exceptions:
        rule = rules[exception.exception_id]
        if any(rule[k] != getattr(exception, k) for k in (
            "condition", "affected_document_ids", "affected_requirement_ids", "alternative_document_ids"
        )) or exception.effect != exception_effect(rule):
            raise KnowledgeUnavailableError("Inconsistent exception scope")
    indexed = {o.document_id: o for o in observations}
    if len(indexed) != len(observations):
        raise ValueError("Resolve conflicting observations before assessment")
    normalized = dict(facts)
    for r in report.requirements:
        if any(rule.conversion for rule in r.rules) and r.normalized_value is not None:
            normalized.update({FIELD.get(r.field_name, r.field_name): r.normalized_value, "income_period": "annual"})
    candidates = get_candidate_documents(service)
    items = [assess_document_status(o, report, candidates, indexed, normalized, conflicts)
             for o in resolve_document_obligations(report, candidates)]
    actions = recommend_document_action(items, service, normalized, deferred)
    return DocumentChecklist(service_id=service, knowledge_pack_id=meta["knowledge_pack_id"],
        knowledge_pack_version=meta["knowledge_version"], fictional=development, items=items,
        readiness=calculate_readiness(items, report, requirements),
        primary_action=actions[0], remaining_actions=actions[1:])
