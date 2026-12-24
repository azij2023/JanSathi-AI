"""Pure projection from a workflow snapshot, current graph and explicit revision."""
from datetime import datetime, timezone
from hashlib import sha256

from backend.knowledge import graph_builder, graph_queries as graph
from backend.knowledge.loader import KnowledgeUnavailableError, KnowledgePackValidationError
from backend.policy.conditions import FIELD
from backend.policy.evaluator import evaluate_service_requirements, get_missing_policy_facts
from backend.workflow.documents import checklist_for_state, get_candidate_documents
from backend.workflow.state import Language, Session
from .evidence import get_report_evidence
from .schemas import Action, CaseFile, ExceptionNote, Metadata, Observation
from .summaries import (build_citizen_summary, build_document_summary, build_mock_application,
                        build_referral_summary, build_requirement_summary, build_spoken_summary, prioritize)
from .translations import DOCUMENTS, FIELDS, WARNING, local, name
from .validation import validate_case_file


def _metadata(state, lang, revision, development, now):
    ref = sha256(b"case:" + state.session_id.bytes).hexdigest()[:12].upper()
    case = f"JS-{ref[:4]}-{ref[4:8]}-{ref[8:]}"
    warning = WARNING if lang == "en" else WARNING + " · " + local(lang, "warning")
    return Metadata(report_id=f"{case}-{revision}-{state.turn_id}-{lang}", case_reference=case,
                    generated_at=now, preferred_language=lang, knowledge_mode="demo" if development else "unavailable",
                    fictional=development, warning=warning if development else None,
                    source_session_revision=revision, report_revision=state.turn_id)


def _citizen(state, lang, missing):
    needed = {FIELD.get(f, f) for f in missing}
    facts = build_citizen_summary(state, lang, needed)
    return dict(citizen_information=facts, missing_information=[f.field for f in facts if f.status == "missing"],
                conflicting_information=[f.field for f in facts if f.status == "conflicting"],
                authority_disclaimer=local(lang, "authority"))


def _assess(state, m):
    lang, service = m.preferred_language, state.selected_service_id
    g = graph_builder._shared()
    expected = dict(knowledge_pack_id=state.knowledge_pack_id, knowledge_version=state.knowledge_pack_version,
                    knowledge_mode="demo", fictional=True, approval_status="demo_only")
    if state.knowledge_mode != "demo" or any(g.graph.get(k) != v for k, v in expected.items()):
        raise KnowledgeUnavailableError("Pack changed")
    conflicts = state.assessment_conflicts()
    policy = evaluate_service_requirements(service, state.collected_facts, conflicts=conflicts, development=True)
    checklist = checklist_for_state(state, policy, conflicts, get_candidate_documents(service), development=True)
    evidence, links, service_refs = get_report_evidence(policy, checklist)
    records = {r["requirement_id"]: r for r in graph.get_service_requirements(service)}
    requirements = build_requirement_summary(policy, records, lang, links)
    items, actions = build_document_summary(checklist, requirements, lang, links)
    actions = prioritize(requirements, actions, state.deferred_fields, lang)
    active = [ExceptionNote(exception_id=e.exception_id, effect=e.effect, sources=links(e.evidence_references),
                explanation=name(lang, graph.get_node_summary("exception", e.exception_id)["explanation"]))
              for e in policy.exceptions if e.exception_id in policy.summary.applicable_exceptions]
    missing = get_missing_policy_facts(policy) + [f for i in checklist.items for f in i.missing_information]
    citizen = _citizen(state, lang, missing)
    m.service_id = service
    m.service_name = name(lang, graph.get_node_summary("service", service)["service_name"])
    m.service_sources = service_refs
    m.knowledge_pack_id = state.knowledge_pack_id
    m.knowledge_version = state.knowledge_pack_version
    info, docs = checklist.readiness.information_completeness, checklist.readiness.document_readiness
    partial = (info.unresolved or docs.unresolved or info.numerator < info.denominator or
               docs.numerator < docs.denominator or citizen["missing_information"] or citizen["conflicting_information"])
    m.assessment_status = "provisional" if partial else "assessed"
    referral = build_referral_summary(requirements, items, lang)
    mock = build_mock_application(m, citizen["citizen_information"], items, actions[0], referral)
    m.report_status = "mock" if mock else "referral" if referral else "preparation"
    case = CaseFile(metadata=m, **citizen, requirements=requirements, applicable_exceptions=active,
                    checklist=items, readiness=checklist.readiness, primary_action=actions[0],
                    remaining_actions=actions[1:], mock_application=mock, referral=referral, evidence=evidence)
    if graph_builder._shared() is not g:
        raise KnowledgeUnavailableError("Graph replaced")
    return validate_case_file(case, state, m.source_session_revision, policy, checklist)


def build_case_file(state: Session, language: Language | None = None, *, revision=None,
                    development=False, generated_at=None) -> CaseFile:
    lang = language or state.preferred_language
    revision = revision if revision is not None else state.turn_id
    meta = _metadata(state, lang, revision, development, generated_at or datetime.now(timezone.utc))
    if not development:
        from backend.knowledge import public_scholarships
        meta.citizen_mode = "public" if public_scholarships.enabled() else "competition"
        pack = public_scholarships.available()
        meta.catalog_version = pack.version if pack else None
    if not development and (state.public_switch or state.public_inquiry or state.marks_stage):
        from backend.workflow.scholarships import pause_message
        message = pause_message(state.model_copy(update={"preferred_language": lang}))
        paused = CaseFile(metadata=meta, citizen_information=[], missing_information=[],
                          conflicting_information=[], authority_disclaimer=local(lang, "authority"),
                          primary_action=Action(code="prepare", label=message, sources=[]),
                          limitation=message, spoken_summary=message)
        return validate_case_file(paused, state, revision)
    case = None
    # No organizer release permits citizen-facing publication of rules or source passages.
    if development and state.selected_service_id:
        try:
            case = _assess(state, meta.model_copy())
        except (KnowledgeUnavailableError, KnowledgePackValidationError, OSError):
            pass
    if case is None:
        observations = [Observation(name=DOCUMENTS[k] if lang == "hi" else k, citizen_reported_status=v,
                                    conflicting_status=state.document_conflicts.get(k))
                        for k, v in sorted(state.document_statuses.items()) if k in DOCUMENTS]
        case = CaseFile(metadata=meta, **_citizen(state, lang, set(state.missing_fields) & FIELDS.keys()),
                        observations=observations, limitation=local(lang, "changed" if development else "unavailable"),
                        primary_action=Action(code="prepare", label=local(lang, "prepare"), sources=[]))
        if not development and state.public_discovery:
            from backend.workflow.scholarships import catalog, guidance
            public = guidance(state.model_copy(update={"preferred_language": lang}), catalog.available())
            if public:
                case.public_scholarship = public
                meta = case.metadata
                meta.knowledge_mode = "public"
                meta.knowledge_pack_id = public.catalog_id
                meta.knowledge_version = public.version
                case.limitation = public.status
                case.primary_action = Action(code="prepare", label=public.next_action, sources=[])
        case.spoken_summary = build_spoken_summary(case)
        validate_case_file(case, state, revision)
    else:
        case.spoken_summary = build_spoken_summary(case)
    return case
