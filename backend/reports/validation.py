"""Reconcile the public projection with the freshly computed authoritative inputs."""
from backend.knowledge.loader import KnowledgeUnavailableError
from .translations import WARNING


def validate_case_file(case, state, revision, policy=None, checklist=None):
    m = case.metadata
    if (m.report_revision != state.turn_id or m.source_session_revision != revision or
            m.fictional != bool(m.warning) or (m.fictional and WARNING not in m.warning)):
        raise ValueError("Invalid report identity")
    if state.public_switch or state.public_inquiry or state.marks_stage:
        from backend.workflow.scholarships import pause_message
        message = pause_message(state.model_copy(update={"preferred_language": m.preferred_language}))
        if (case.citizen_information or case.observations or case.public_scholarship
                or case.spoken_summary != message or case.primary_action.label != message or case.limitation != message):
            raise ValueError("Paused case contains personal guidance")
    if case.public_scholarship or state.public_discovery or m.knowledge_mode == "public":
        from backend.workflow.scholarships import guidance, catalog
        projected = guidance(state.model_copy(update={"preferred_language": m.preferred_language}), catalog.available())
        if case.public_scholarship != projected or bool(projected) != (m.knowledge_mode == "public"):
            raise ValueError("Unauthorized or stale public case")
        if projected and (m.fictional or m.knowledge_pack_id != projected.catalog_id
                          or m.knowledge_version != projected.version or case.limitation != projected.status
                          or case.primary_action.label != projected.next_action
                          or case.spoken_summary != projected.spoken + " " + case.authority_disclaimer):
            raise ValueError("Public case identity or summary mismatch")
    if not checklist:
        if case.readiness or case.evidence or case.requirements or case.checklist or not case.limitation:
            raise ValueError("Incomplete report cannot carry conclusions")
        return case
    if (m.service_id != checklist.service_id or m.service_id != state.selected_service_id or
            m.knowledge_pack_id != checklist.knowledge_pack_id or m.knowledge_version != checklist.knowledge_pack_version
            or m.fictional != checklist.fictional or any(
                r.knowledge_pack_id != m.knowledge_pack_id or r.knowledge_version != m.knowledge_version
                for r in policy.requirements)):
        raise KnowledgeUnavailableError("Inconsistent scope")
    if case.readiness != checklist.readiness or [
        (i.obligation_id, i.citizen_reported_status, i.fulfilment_status, i.accepted_alternative_id) for i in case.checklist
    ] != [(i.obligation_id, i.citizen_reported_status, i.fulfilment_status, i.accepted_alternative_id)
          for i in checklist.items if i.fulfilment_status != "NOT_APPLICABLE"]:
        raise ValueError("Document projection mismatch")
    if [(r.requirement_id, r.assessment_status) for r in case.requirements] != [
        (r.requirement_id, r.assessment_status) for r in policy.requirements
    ]:
        raise ValueError("Requirement projection mismatch")
    if [e.exception_id for e in case.applicable_exceptions] != policy.summary.applicable_exceptions:
        raise ValueError("Exception projection mismatch")
    if case.mock_application and (not m.fictional or case.mock_application.warning != m.warning
                                  or case.mock_application.service_name != m.service_name
                                  or m.assessment_status != "assessed"):
        raise ValueError("Invalid preview")
    refs = {s.reference for s in case.evidence if s.fictional == m.fictional}
    if len(refs) != len(case.evidence) or not m.service_sources or not refs.issuperset(m.service_sources):
        raise KnowledgeUnavailableError("Unverified service references")
    for row in [*case.requirements, *case.checklist, *case.applicable_exceptions, case.primary_action,
                *case.remaining_actions, case.mock_application, case.referral,
                *(a for i in case.checklist for a in [i.recommended_action, *i.alternatives])]:
        if row and (not row.sources or not refs.issuperset(row.sources)):
            raise KnowledgeUnavailableError("Missing citation")
    return case
