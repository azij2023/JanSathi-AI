"""Reconstruct a continuation from permitted facts, never from stored conclusions."""
from backend import config
from backend.database.schemas import InvalidProgress
from backend.knowledge.graph_builder import _shared
from backend.knowledge.graph_queries import get_node_summary, get_service_documents
from backend.knowledge.loader import KnowledgeUnavailableError
from . import nodes, preparation, recovery, scholarships, spoken
from .confirmation import ask_percentage, confirm
from .documents import ask_document, canonical
from .questions import clarify, describe, local
from .state import Turn


def restore_workflow_state(state, development):
    # A restoration is not a citizen turn. No extraction, retrieval or provider call.
    t = Turn(**state.model_dump(), development=development, current_message=" ", operation="resume")
    t.invalidate_assessments()
    pending = t.pending_field
    t.pending_field = t.pending_question = ""
    t.retrieved_source_ids.clear()
    t.evidence_references.clear()
    changed = unavailable = False
    if t.selected_service_id or t.knowledge_pack_id:
        expected = "demo" if development else "approved"
        if t.knowledge_mode != expected:
            raise InvalidProgress
        try:
            if config.KNOWLEDGE_MODE != expected:
                raise KnowledgeUnavailableError
            meta = _shared().graph
            if meta["fictional"] != development or meta["knowledge_mode"] != expected:
                raise KnowledgeUnavailableError
            changed = (meta["knowledge_pack_id"], meta["knowledge_version"]) != (
                t.knowledge_pack_id, t.knowledge_pack_version)
            if t.selected_service_id:
                service = get_node_summary("service", t.selected_service_id)
                if not service or service["active_status"] != "active":
                    raise KnowledgeUnavailableError
                if changed:
                    # Preserve observations by stable ID, never guess from a reused alias.
                    current = {d["document_id"]: canonical(d) for d in get_service_documents(t.selected_service_id)}
                    mapping = {name: current[key] for name, key in t.document_ids.items() if key in current}
                    for attr in ("document_statuses", "document_conflicts", "document_ids"):
                        setattr(t, attr, {mapping[k]: v for k, v in getattr(t, attr).items() if k in mapping})
                    t.deferred_fields.clear()
                    t.confirmation_fields.clear()
                t.knowledge_pack_id = meta["knowledge_pack_id"]
                t.knowledge_pack_version = meta["knowledge_version"]
                if nodes.assess(t) == "finalize":
                    raise KnowledgeUnavailableError
                nodes.question(t)
                if not changed and pending.startswith("document:") and not t.conflicting_facts:
                    for doc in get_service_documents(t.selected_service_id):
                        if (pending == "document:" + canonical(doc) and pending not in t.deferred_fields
                                and t.document_statuses.get(canonical(doc), "unknown") == "unknown"):
                            ask_document(t, doc)
                            break
            elif development:
                t.operation = "resume"
                nodes.knowledge(t)
        except (KnowledgeUnavailableError, ValueError, OSError):
            unavailable = True
            t.invalidate_assessments()
            t.confirmation_fields.clear()
            t.workflow_status = "knowledge_unavailable"
            t.current_stage = "knowledge_unavailable"
    elif not development and t.review:
        from .hybrid import prompt
        prompt(t)
    elif not development and t.income_draft and pending in spoken.FIELDS:
        spoken.prompt(t)
    elif not development and not t.public_discovery and t.certificate_stage:
        t.pending_field, t.pending_question = scholarships.question(t)
    elif t.conflicting_facts:
        clarify(t)
    elif (not development and t.public_discovery and pending.startswith("public_")
            and scholarships.catalog.available()):
        t.pending_field, t.pending_question = scholarships.question(t)
    elif not development and pending in recovery.STATUS and not t.confirmation_fields:
        recovery.clarify_status(t, pending=="status_candidate")
    elif not development and pending in preparation.PROMPTS and (pending in preparation.MENU or not t.confirmation_fields):
        preparation.prompt(t, pending)
    elif pending == "percentage_meaning" and t.pending_percentage is not None:
        ask_percentage(t)
    elif pending == "exam_context" and "marks_percentage" in t.collected_facts:
        confirm(t, "marks_percentage")
    elif t.confirmation_fields and pending in t.collected_facts:
        confirm(t, pending)
    elif t.confirmation_fields:
        t.pending_field = pending
        t.pending_question = local(t, "Are these details correct?", "क्या यह जानकारी सही है?",
                                   "Kya yeh details sahi hain?")
    if not t.pending_question and not t.selected_service_id and not development:
        t.pending_question = local(t, "What would you like to add or correct?",
                                   "आप क्या जोड़ना या सुधारना चाहते हैं?", "Kya add ya correct karna chahenge?")
    summary = local(t, "Saved progress", "सुरक्षित प्रगति", "Saved progress")
    details = preparation.summary(t)[0] if not development and t.support_requested else describe(t, t.collected_facts)
    if details:
        summary += " — " + details
    if t.document_statuses:
        labels = {"available": ("available", "उपलब्ध", "available"), "missing": ("missing", "नहीं है", "nahi hai"),
                  "unknown": ("unknown", "अज्ञात", "pata nahi"), "pending": ("pending", "लंबित", "pending"),
                  "expired": ("expired", "अवधि समाप्त", "expired")}
        summary += ". " + ", ".join(f"{name} ({local(t, *labels[status])})"
                                     for name, status in sorted(t.document_statuses.items()))
    if not development and (t.public_switch or t.public_inquiry or t.marks_stage):
        t.pending_field, t.pending_question = scholarships.question(t)
        summary = scholarships.pause_message(t)
    if changed and not unavailable:
        summary += local(t, ". Guidance changed. Progress reassessed.", "। जानकारी बदली है। फिर से आकलन किया गया।",
                         ". Guidance badli hai. Dobara assess kiya.")
    if not development and scholarships.catalog.enabled():
        pack = scholarships.catalog.available()
        version = pack.version if pack else ""
        changed = t.public_version != version
        t.public_version = version
        if changed or not pack:
            t.public_review = True
            summary += local(t, ". Public catalog changed or unavailable. Review your case again.",
                             "। सार्वजनिक सूची बदली या अनुपलब्ध है। विवरण जाँचें।",
                             ". Public catalog badla ya available nahi hai. Case check karein.")
        return t, summary, changed, not pack
    if unavailable or (not development and not t.knowledge_pack_id and (
            config.KNOWLEDGE_MODE != "approved" or not config.KNOWLEDGE_PACK_PATH)
            and not scholarships.catalog.available()):
        unavailable = True
        summary += local(t, ". Approved service information is unavailable.",
                         "। स्वीकृत सेवा जानकारी उपलब्ध नहीं है।", ". Approved information available nahi hai.")
    if t.document_checklist:
        metric = t.document_checklist.readiness.document_readiness
        summary += f". Documents {metric.numerator}/{metric.denominator}"
        if metric.unresolved:
            summary += " (provisional)"
    if development:
        summary = "[Fictional demo] " + summary
    return t, summary, changed and not unavailable, unavailable
