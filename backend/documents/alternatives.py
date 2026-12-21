"""Only directed, single-hop substitutions within one service."""
from backend.knowledge import graph_queries as graph
from backend.policy.conditions import combine, evaluate_applicability
from backend.policy.schemas import Truth as T
from .explanations import citations
from .schemas import AlternativeAssessment, DocumentObservation


def get_permitted_alternatives(obligation, candidates, exceptions):
    key = obligation.document_id
    declared = {d["document_id"] for d in graph.get_document_alternatives(key)}
    declared.update(a for e in exceptions if e.effect == "alternative_document"
                    and key in e.affected_document_ids for a in e.alternative_document_ids)
    return sorted(declared.intersection(obligation.alternative_document_ids, candidates) - {key})


def evaluate_alternative_applicability(obligation, doc, applicability, observation, facts, conflicts):
    key = doc["document_id"]
    refs = citations(obligation.service_id, "document", key)
    rules = [e for e in applicability.exceptions if key in e.alternative_document_ids]
    check = evaluate_applicability(doc, facts, conflicts)
    # A shared document edge cannot import a service-specific exception.
    restricted = any(key in e["alternative_document_ids"]
                     for e in graph.get_document_exceptions(obligation.document_id))
    ambiguous = (not refs or (restricted and not rules) or
                 any(e.effect != "alternative_document" or not e.evidence_references for e in rules))
    if rules:
        check = combine("all", [check, combine("any", [e.evaluation for e in rules])])
    if doc["associated_requirement_ids"] and not set(obligation.associated_requirement_ids).issubset(
            doc["associated_requirement_ids"]):
        ambiguous = True
    needed = sorted(set(check.missing_fields + check.conflicting_fields))
    return AlternativeAssessment(**observation.model_dump(), document_name=doc["document_name"],
        applicability_status=check.truth, applicable_when=doc.get("applicable_when"),
        exception_ids=[e.exception_id for e in rules], missing_information=needed,
        evidence_references=refs, human_review_required=check.truth != T.FALSE and (
            ambiguous or check.truth == T.UNKNOWN and not needed))


def resolve_alternative_fulfilment(obligation, applicability, candidates, observations, facts, conflicts):
    alternatives = []
    for key in get_permitted_alternatives(obligation, candidates, applicability.exceptions):
        obs = observations.get(key) or DocumentObservation(document_id=key, citizen_reported_status="unknown")
        alternatives.append(evaluate_alternative_applicability(
            obligation, candidates[key], applicability, obs, facts, conflicts))
    accepted = next((a.document_id for a in alternatives if a.applicability_status == T.TRUE
                     and not a.human_review_required and not a.conflicting_status
                     and a.citizen_reported_status == "available"), None)
    return alternatives, accepted
