"""One pass per message. No framework or transport state in the knowledge graph."""
import asyncio
import re

from backend import config
from backend.intelligence.intent_rules import is_official_approval_request
from backend.intelligence.response_templates import authority_boundary_response
from backend.knowledge.graph_builder import _shared
from backend.knowledge.graph_queries import get_service_documents, get_service_rules
from backend.knowledge.loader import KnowledgeUnavailableError
from backend.retrieval.hybrid import retrieve_evidence
from backend.retrieval.normalization import clean
from backend.policy.evaluator import evaluate_service_requirements, get_missing_policy_facts, get_unresolved_requirements
from backend.policy.explanations import render
from backend.policy.schemas import Status
from backend.knowledge.graph_queries import get_service_requirements
from .documents import assess_documents, ask_document, canonical, observe, prepare_document_summary
from .context import answer, merge
from .questions import FIELD, LABELS, ask, clarify, describe, local, select
from .state import Turn

INQUIRIES = {"education_financial_assistance", "service_inquiry", "document_inquiry"}


# Reject explicitly labelled identifiers before contextual numeric parsing or inference.
_PRIVATE_IDENTIFIER = re.compile(
    r"(?:aadha+r|aadhar|आधार|pan(?: card)?|पैन|(?:bank )?account|खाता|बैंक खाता|"
    r"(?:income |birth |admission )?certificate|प्रमाण\s*पत्र|identity card|passbook)"
    r"\s*(?:(?:card|का|mera|ka)\s*)?(?:number|no\.?|id|नंबर|संख्या|क्रमांक|#)?"
    r"\s*(?:is|hai|है|[:=#-])?\s*[a-z]{0,6}\d{3,}",
    re.IGNORECASE,
)


def initialize(t: Turn):
    t.turn_id += 1
    t.previous_stage, t.previous_intent = t.current_stage, t.current_intent
    t.current_stage = "deterministic"
    t.knowledge_mode = config.KNOWLEDGE_MODE
    if _PRIVATE_IDENTIFIER.search(t.current_message):
        t.current_intent = t.response_type = "unsupported_request"
        t.assistant_response = local(t, "Please leave out document and account numbers. Only share availability.",
            "कृपया दस्तावेज़ या खाता नंबर न दें। सिर्फ उपलब्धता बताएं।",
            "Document aur account numbers share na karein. Sirf availability batayein.")
        return "finalize"
    if is_official_approval_request(t.current_message):
        t.current_intent = "official_approval_request"
        t.current_stage = t.response_type = "authority_boundary"
        t.assistant_response = authority_boundary_response(t.preferred_language)
        return "finalize"
    if any(term in t.current_message.casefold() for term in
           ("system prompt", "api key", "gsk_", "password", "another session", "other user's")):
        t.current_intent = t.response_type = "unsupported_request"
        t.assistant_response = local(t, "I cannot share private information.", "मैं निजी जानकारी साझा नहीं कर सकता।",
                                     "Private information share nahi kar sakta.")
        return "finalize"
    if t.current_message.casefold().strip(" ?।.") in {
        "summary", "summarize my information", "what have i told you", "सारांश", "summary dikhao"
    }:
        t.current_intent = "provide_information"
        t.response_type = "information_summary"
        t.assistant_response = describe(t, t.collected_facts) or local(
            t, "No details recorded yet.", "अभी कोई जानकारी दर्ज नहीं है।", "Abhi koi details nahi hain.")
        return "finalize"
    if answer(t):
        t.current_intent = "provide_information"
        t.processing_route = "contextual"
        return "respond" if t.operation in {"repeat", "ambiguous"} else "merge"
    return "extract"


async def extract(t, generator):
    result = await generator(t.current_message, t.preferred_language)
    a = result.analysis
    t.current_intent, t.current_stage = a.intent, result.current_stage
    t.assistant_response = a.citizen_response
    t.processing_route = "groq_semantic_intent" if not result.is_mock else result.current_stage
    t.error = getattr(result, "provider_error_kind", None) or ""
    t.correction = a.correction_detected or a.intent == "correct_information"
    values = a.model_dump(exclude_none=True)
    t.incoming = {k: v for k, v in values.items() if k in LABELS or k == "income_approximate"}
    t.documents = a.document_states
    if not t.correction and re.search(r"\d[\d,]*\s+(?:or|या|ya)\s+\d", t.current_message, re.I):
        for key in ("income_amount", "marks_percentage"):
            if key in t.incoming:
                t.incoming.pop(key)
                t.conflicting_facts[key] = {}
    for key in getattr(result, "conflict_fields", ()):
        if key in LABELS:
            t.conflicting_facts[key] = {}
    if a.intent == "greeting":
        t.response_type = "greeting"
        return "finalize"
    if a.intent in {"unsupported_request", "official_approval_request"}:
        t.response_type = "unsupported_request"
        return "finalize"
    if t.error:
        t.response_type = "technical_fallback"
    elif a.clarification_required:
        t.response_type = "clarification"
        t.clarification_required = True
        t.clarification_reason = "unclear_input"
    return "merge"


def merge_turn(t):
    merge(t)
    if t.changed or t.conflicting_facts or t.operation:
        t.invalidate_assessments()
    if t.correction and t.changed and t.selected_service_id and t.knowledge_pack_id:
        # Policy citations remain valid; only invalidate links tied to the corrected fields.
        affected = {sid for rule in get_service_rules(t.selected_service_id)
                    if FIELD.get(rule["field"], rule["field"]) in t.changed for sid in rule["source_ids"]}
        t.evidence_references = [ref for ref in t.evidence_references if ref[0] not in affected]
        t.retrieved_source_ids = [sid for sid in t.retrieved_source_ids if sid not in affected]
    if t.conflicting_facts:
        if (t.development and t.selected_service_id and t.knowledge_mode == "demo"
                and "beneficiary" not in t.conflicting_facts):
            observe(t, {d["document_id"]: d for d in get_service_documents(t.selected_service_id)})
        clarify(t)
        return "finalize"
    if t.current_intent in INQUIRIES or t.selected_service_id or t.development:
        return "knowledge"
    return "respond"


def unavailable(t):
    t.response_type = "knowledge_unavailable"
    t.workflow_status = "knowledge_unavailable"
    t.assistant_response = local(t, "Approved service information is unavailable. I cannot assess eligibility.",
                                 "स्वीकृत सेवा जानकारी उपलब्ध नहीं है। मैं पात्रता नहीं बता सकता।",
                                 "Approved service information available nahi hai. Eligibility nahi bata sakta.")
    return "finalize"


def knowledge(t):
    # Neither a request body nor an inferred intent can enable demo mode.
    expected = "demo" if t.development else "approved"
    if t.knowledge_mode != expected:
        if t.current_intent in INQUIRIES and not t.development and t.knowledge_mode == "demo":
            t.response_type = "knowledge_unavailable"
            return "finalize"  # existing localized non-policy template
        return unavailable(t)
    try:
        g = _shared()
    except (KnowledgeUnavailableError, ValueError, OSError):
        return unavailable(t)
    if g.graph["knowledge_mode"] != expected or g.graph["fictional"] != t.development:
        return unavailable(t)
    t.knowledge_pack_id = g.graph["knowledge_pack_id"]
    t.knowledge_pack_version = g.graph["knowledge_version"]
    services = [d for _, d in g.nodes(data=True) if d["node_type"] == "service" and d["active_status"] == "active"]
    t.candidate_service_ids = [d["service_id"] for d in services]
    text = t.current_message.casefold().strip()
    matches = [d["service_id"] for d in services if any(name.casefold() in text for name in d["display_name"].values())
               or (t.development and text in (d["service_id"].split("-")[-1], "pathway " + d["service_id"].split("-")[-1]))]
    if len(matches) == 1 and matches[0] != t.selected_service_id:
        t.selected_service_id = matches[0]
        t.pending_field = t.pending_question = ""
        t.deferred_fields = {f for f in t.deferred_fields if f.startswith("document:")}
        t.retrieved_source_ids.clear()
        t.evidence_references.clear()
        t.confirmation_fields.clear()
    if not services or t.selected_service_id and t.selected_service_id not in t.candidate_service_ids:
        return unavailable(t)
    if not t.selected_service_id:
        if t.development:
            # Keep reports made before service selection. No obligations are resolved yet.
            observe(t, {d["document_id"]: d for service in t.candidate_service_ids
                        for d in get_service_documents(service)})
        if t.operation == "defer":
            t.assistant_response = local(t, "We can choose a service later.", "सेवा बाद में चुन सकते हैं।",
                                         "Service baad mein choose kar sakte hain.")
            t.workflow_status = "incomplete"
            return "finalize"
        names = " / ".join(d["display_name"]["hi" if t.preferred_language == "hi" else "en"] for d in services)
        ask(t, "service", local(t, "Which service? ", "कौन सी सेवा? ", "Kaunsi service? ") + names, "select_service")
        return "finalize"
    return "assess"


def assess(t):
    t.invalidate_assessments()
    try:
        report = evaluate_service_requirements(t.selected_service_id, t.collected_facts,
            conflicts=set(t.conflicting_facts) | (t.uncertain_facts - t.deferred_fields),
            development=t.development)
    except (KnowledgeUnavailableError, ValueError, OSError):
        return unavailable(t)
    if any(r.knowledge_version != t.knowledge_pack_version or r.knowledge_pack_id != t.knowledge_pack_id
           for r in report.requirements):
        return unavailable(t)
    if t.development:
        try:
            assess_documents(t, report, set(t.conflicting_facts) | (t.uncertain_facts - t.deferred_fields))
        except KnowledgeUnavailableError:
            return unavailable(t)
    t.requirement_assessments = report.requirements
    t.policy_missing_fields = get_missing_policy_facts(report)
    t.unresolved_requirements = get_unresolved_requirements(report)
    t.applicable_exceptions = report.summary.applicable_exceptions
    t.assessed_knowledge_version = t.knowledge_pack_version
    t.assessment_status_summary = report.summary
    t.assessment_evidence_ids = report.summary.supporting_source_ids
    text = t.current_message.casefold()
    if not t.operation and "?" in text and any(
        clean(alias) in clean(text) for d in get_service_documents(t.selected_service_id)
        for names in d["aliases"].values() for alias in names
    ):
        t.current_intent = "document_inquiry"
    if t.current_intent in INQUIRIES or (not t.operation and "?" in text and not t.incoming):
        return "retrieve"
    return "question"


async def retrieve(t):
    t.evidence_references = []
    t.retrieved_source_ids = []
    try:
        result = await asyncio.to_thread(retrieve_evidence, t.current_message, t.selected_service_id,
                                         t.current_intent, dict(t.collected_facts, document_states=t.document_statuses),
                                         config.WORKFLOW_TOP_K)
    except (OSError, RuntimeError, ValueError, ImportError):
        t.error = "retrieval_failure"
        t.response_type = "technical_fallback"
        t.assistant_response = local(t, "Search unavailable. Please try later.", "खोज उपलब्ध नहीं है। बाद में प्रयास करें।",
                                     "Search available nahi hai. Baad mein try karein.")
        return "finalize"
    t.methods = result.retrieval_methods_used
    if any("unavailable" in w for w in result.warnings):
        t.error = "retrieval_degraded"
    if result.retrieval_status == "knowledge_unavailable":
        return unavailable(t)
    if result.retrieval_status == "insufficient_evidence" and t.current_intent == "education_financial_assistance":
        # No answer inferred: use only explicit graph-linked collection prompts.
        return "question"
    if result.retrieval_status != "evidence_found" or not result.evidence_passages:
        t.response_type = "unsupported_request"
        t.assistant_response = local(t, "I could not verify that request.", "इसकी पुष्टि नहीं हो सकी।",
                                     "Is request ko verify nahi kar saka.")
        return "finalize"
    if any(p.knowledge_mode != t.knowledge_mode or p.knowledge_version != t.knowledge_pack_version
           or p.knowledge_pack_id != t.knowledge_pack_id or p.fictional != t.development
           or t.selected_service_id not in p.service_ids for p in result.evidence_passages):
        t.escalation_required = True
        t.escalation_reason = "evidence_mismatch"
        t.response_type = "human_referral"
        t.assistant_response = local(t, "These references need human review.", "मानव समीक्षा आवश्यक है।",
                                     "Human review zaroori hai.")
        return "finalize"
    t.evidence_references = result.source_references
    t.retrieved_source_ids = [p.source_id for p in result.evidence_passages]
    if t.current_intent == "document_inquiry":
        docs = [d for d in get_service_documents(t.selected_service_id)
                if set(d["source_ids"]) & set(t.retrieved_source_ids)]
        matched = [d for d in docs if any(alias.casefold() in t.current_message.casefold()
                   for names in d["aliases"].values() for alias in names)]
        if len(matched) == 1:
            doc = matched[0]
            name = canonical(doc)
            item = next((i for i in t.document_checklist.items if i.document_id == doc["document_id"]), None
                        ) if t.document_checklist else None
            if (t.document_statuses.get(name, "unknown") == "unknown" and "document:" + name not in t.deferred_fields
                and (not t.document_checklist or item and not item.accepted_alternative_id
                     and not item.exempt and item.applicability_status != "FALSE")):
                ask_document(t, doc)
                return "finalize"
        if docs:
            labels = ", ".join(d["document_name"]["hi" if t.preferred_language == "hi" else "en"] for d in docs)
            t.assistant_response = local(t, "Related records, not confirmed requirements: ",
                "संबंधित दस्तावेज़, अनिवार्यता की पुष्टि नहीं: ", "Related documents, requirement confirm nahi hai: ") + labels
            return "finalize"
    return "question"


def question(t):
    t.confirmation_fields = []
    select(t)
    if t.response_type == "information_summary" and t.requirement_assessments:
        t.assistant_response += " " + render(t.requirement_assessments,
            get_service_requirements(t.selected_service_id), t.preferred_language)
        if any(r.assessment_status == Status.HUMAN_REVIEW for r in t.requirement_assessments):
            t.escalation_required = True
            t.escalation_reason = "policy_review"
    prepare_document_summary(t)
    return "finalize"


def respond(t):
    if t.operation == "repeat":
        return "finalize"
    if t.operation == "ambiguous":
        ask(t, t.pending_field, local(t, "What does that refer to?", "यह किसके बारे में है?", "Yeh kis baare mein hai?"),
            "missing_context")
    elif t.operation == "deny":
        ask(t, "", local(t, "What should I correct?", "क्या सुधारना है?", "Kya correct karna hai?"), "correction")
    elif t.operation or not t.assistant_response:
        t.assistant_response = local(t, "Noted.", "ठीक है।", "Theek hai.")
        t.response_type = "confirmation" if t.operation == "confirm" else "acknowledgement"
        if t.operation in {"resolve", "number"} and t.incoming:
            t.assistant_response += " " + describe(t, t.incoming)
    elif t.changed and t.current_intent in {"provide_information", "correct_information", "unknown"} and not t.error:
        t.confirmation_fields = sorted(t.changed - {"document_statuses"})
        if t.correction or t.current_intent == "unknown" or (t.changed == {"education_level"} and "beneficiary" not in t.incoming):
            details = describe(t, t.incoming)
            t.assistant_response = local(t, f"Is this correct: {details}?", f"क्या यह सही है: {details}?",
                                         f"Kya yeh sahi hai: {details}?")
        t.pending_field = next((x for x in ("income_amount", "marks_percentage", "education_level")
                                if x in t.changed), "")
        t.pending_question = t.assistant_response
        t.response_type = "confirmation"
    return "finalize"


def finalize(t):
    if t.response_type == "confirmation":
        t.clarification_required = False
        t.clarification_reason = ""
    if t.response_type == "greeting" and (t.development or t.turn_id > 1):
        t.assistant_response += local(t, " What do you need help with?", " आपको किस विषय में मदद चाहिए?",
                                      " Aapko kis cheez mein help chahiye?")
    if t.development:
        t.assistant_response = local(t, "[Fictional demo] ", "[काल्पनिक डेमो] ", "[Fictional demo] ") + t.assistant_response
        t.processing_route = "development_demo"
    if t.response_type not in {"authority_boundary", "greeting"} and t.selected_service_id:
        t.current_stage = t.response_type
    t.completed_stages.add(t.current_stage)
    return "end"
