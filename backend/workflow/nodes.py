"""One pass per message. No framework or transport state in the knowledge graph."""
import asyncio
import re

from backend import config
from backend.intelligence.normalization import contextual_income_change, has_correction_cue, interpret_income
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
from backend.intelligence.semantics import RESULTS, SPEAKER_RESULT
from . import interactive, recovery, preparation, scholarships
from . import spoken
from .confirmation import acknowledge_percentage, ask_percentage, confirm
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
    t.knowledge_mode = ("public" if not t.development and scholarships.catalog.enabled()
                        else config.KNOWLEDGE_MODE)
    screened = t.current_message
    if t.public_discovery and re.search("expir|समाप्त|खत्म", screened, re.I):
        # Only an isolated ISO calendar expression following a certificate label.
        screened = re.sub(r"(certificate|प्रमाण\s*पत्र)\s+20\d\d-\d\d-\d\d(?=\s+(?:ko|को|expir|समाप्त|खत्म))",
                          r"\1 DATE", screened, flags=re.I)
    if _PRIVATE_IDENTIFIER.search(screened):
        t.current_intent = t.response_type = "unsupported_request"
        t.assistant_response = local(t, "Please leave out document and account numbers. Only share availability.",
            "कृपया दस्तावेज़ या खाता नंबर न दें। सिर्फ उपलब्धता बताएं।",
            "Document aur account numbers share na karein. Sirf availability batayein.")
        return "finalize"
    if is_official_approval_request(t.current_message) and not (t.public_discovery and not t.conflicting_facts):
        t.current_intent = "official_approval_request"
        t.current_stage = t.response_type = "authority_boundary"
        t.assistant_response = authority_boundary_response(t.preferred_language)
        return "finalize"
    if any(term in t.current_message.casefold() for term in
           ("system prompt", "api key", "gsk_", "password", "otp", "another session", "other user's")):
        t.current_intent = t.response_type = "unsupported_request"
        t.assistant_response = local(t, "I cannot share private information.", "मैं निजी जानकारी साझा नहीं कर सकता।",
                                     "Private information share nahi kar sakta.")
        return "finalize"
    from backend.intelligence.citizen import requested
    if (t.review or requested.get()) and not t.development and scholarships.catalog.enabled():
        return "interpret"
    return local_dispatch(t)


def local_dispatch(t):
    if route := scholarships.handle(t):
        return route
    if route := preparation.handle(t):
        return route
    if t.current_message.casefold().strip(" ?।.") in {
        "summary", "summarize my information", "what have i told you", "सारांश", "summary dikhao"
    }:
        t.current_intent = "provide_information"
        t.response_type = "information_summary"
        t.assistant_response = describe(t, t.collected_facts) or local(
            t, "No details recorded yet.", "अभी कोई जानकारी दर्ज नहीं है।", "Abhi koi details nahi hain.")
        return "finalize"
    if t.interactive and interactive.OTHER.search(t.current_message):
        t.current_intent = t.response_type = "unsupported_request"
        t.assistant_response = local(t, "This demo only covers student support. You can ask about school expenses.",
            "यह डेमो केवल विद्यार्थी सहायता के लिए है। स्कूल के खर्च के बारे में पूछ सकते हैं।",
            "Yeh demo sirf student support ke liye hai. School fees ke baare mein pooch sakte hain.")
        return "finalize"
    # Explicit edits have precedence over a pending short-answer prompt. Leave
    # document replies, bare negations and scoped enrolment answers to answer().
    if has_correction_cue(t.current_message) and re.search(
            r"\d|%|₹|\b(?:income|salary|marks|class|lakh|laakh|aay|exam)\b|आय|अंक|कक्षा|लाख|प्रतिशत",
            t.current_message, re.I):
        return "extract"
    if t.interactive and t.current_message.strip(" .!?।").casefold() in {
            "human help","human review","talk to a person","insaan se baat","किसी से बात करनी है"}:
        t.response_type = "human_referral"
        t.assistant_response = local(t,"You can share the partial report with a person you trust. This demo cannot connect a live agent.",
            "अधूरी रिपोर्ट किसी भरोसेमंद व्यक्ति को दिखा सकते हैं। यहाँ किसी अधिकारी से संपर्क नहीं होता।",
            "Adhoori report kisi bharosemand vyakti ko dikha sakte hain. Is demo mein live agent nahi hai.")
        return "finalize"
    if route := recovery.handle(t):
        return route
    if answer(t):
        t.current_intent = "education_financial_assistance" if t.operation == "support" else "provide_information"
        t.processing_route = "contextual"
        if t.interactive and t.operation == "ambiguous" and t.candidate_service_ids:
            return "merge"
        return "respond" if t.operation in {"repeat", "ambiguous"} else "merge"
    return "extract"


async def extract(t, generator):
    pending_income = t.pending_field == "income_amount"
    message = t.current_message
    if not t.development and scholarships.catalog.enabled() and not t.collected_facts:
        # A speaker identifying their role is not volunteering a second applicant.
        message = re.sub(r"^(?:i am (?:a |the )?guardian|main guardian hoon|मैं अभिभावक हूँ)[.,।]\s*"
                         r"(?=my (?:son|daughter)\b|mer[ai] bet[ai]\b|मेरी बेटी|मेरा बेटा)", "", message, flags=re.I)
    result = await generator(message, t.preferred_language)
    a = result.analysis
    t.current_intent, t.current_stage = a.intent, result.current_stage
    t.assistant_response = a.citizen_response
    t.processing_route = "groq_semantic_intent" if not result.is_mock else result.current_stage
    t.error = getattr(result, "provider_error_kind", None) or ""
    t.correction = a.correction_detected or a.intent == "correct_information"
    values = a.model_dump(exclude_none=True)
    t.incoming = {k: v for k, v in values.items() if k in LABELS or k == "income_approximate"}
    # A third-person reference cannot silently switch the active student.
    relation = t.collected_facts.get("beneficiary")
    # An age mentioned by the speaker outside a student context is not
    # evidence of the beneficiary's age. Keep it out of saved case facts.
    if "age" in t.incoming and "beneficiary" not in t.incoming and (
            not relation or relation != "self" and re.search(
                r"\bi am\b|\bmy age\b|मैं|मेरी उम्र|\bmain\b", t.current_message, re.I)):
        t.incoming.pop("age")
    pronoun = re.match(r"^(he|his|him|she|her)\b", t.current_message.strip(), re.I)
    if pronoun and "beneficiary" not in t.incoming and (
            (relation in {"son", "brother"} and pronoun[1].lower() in {"she", "her"}) or
            (relation in {"daughter", "sister"} and pronoun[1].lower() in {"he", "his", "him"})):
        t.conflicting_facts["beneficiary"] = {}
        t.incoming.clear()
        return "merge"
    if (t.interactive and re.search(r"\b(?:under (?:a |the )?guardian['’]s care|guardian ki care mein hai)\b",t.current_message,re.I)
            and not re.search(r"\?|not|never|nahi|maybe|might|if ",t.current_message,re.I)):
        t.incoming["guardian_care"] = True
    guard_status = t.interactive or (not t.development and t.incoming.get("student_status") == "enrolled")
    if guard_status and "student_status" in t.incoming and (
            "?" in t.current_message or re.search(r"\b(?:maybe|might|previously|probably|if|was|isn't|never|not yet)\b|शायद|shayad",t.current_message,re.I)):
        t.incoming.pop("student_status")
    if t.correction and "income_amount" in t.collected_facts and "income_amount" not in t.incoming:
        change = contextual_income_change(t.current_message, t.collected_facts["income_amount"])
        if change:
            t.incoming["income_amount"] = change.amount
        elif not a.document_states and re.search(
                r"\bincome\b|\baay\b|आय|\b(?:instead of|i meant)\b.{0,12}\d{4,}", t.current_message, re.I):
            monthly = re.search(r"monthly|per month|मासिक|mahina", t.current_message, re.I)
            annual = re.search(r"annual|yearly|per year|सालाना|वार्षिक|saa?lana", t.current_message, re.I)
            if bool(monthly) != bool(annual) and not re.search(r"\d|₹|lakh|लाख", t.current_message, re.I):
                t.incoming["income_period"] = "monthly" if monthly else "annual"
            else:
                t.conflicting_facts["income_amount"] = {}
                t.confirmed_facts.discard("income_amount")
    t.percentages = getattr(result, "percentages", ())
    reported = next((p for p in t.percentages if p.kind in RESULTS), None)
    if "marks_percentage" in t.incoming:
        if not reported:
            t.incoming.pop("marks_percentage")
        else:
            context = reported.kind
            if (t.collected_facts.get("beneficiary") not in {None, "self"}
                    and SPEAKER_RESULT.search(t.current_message) and "beneficiary" not in t.incoming
                    # Isolated scripted policy replays correct the single existing score in place.
                    and not (t.development and not t.interactive and t.correction and "marks_percentage" in t.collected_facts)):
                context = "unattributed"
                t.conflicting_facts["beneficiary"] = {}
                t.incoming.pop("previous_exam_level", None)
                if t.correction:
                    t.collected_facts.pop("previous_exam_level", None)
                    t.fact_provenance.pop("previous_exam_level", None)
                    t.confirmed_facts.discard("previous_exam_level")
            elif "previous_exam_level" in t.incoming:
                exam = t.incoming["previous_exam_level"]
                grade = t.incoming.get("education_level", t.collected_facts.get("education_level"))
                if grade and grade != f"Class {int(exam.split()[-1]) + 1}":
                    context = "reported"
                else:
                    context = "previous"
            elif t.selected_service_id and (t.pending_field == "marks_percentage"
                                            or context == "achieved" and t.development and not t.interactive):
                # The isolated pathways ask for a single past result. Public chat has no such scope.
                context = "previous"
            t.incoming["marks_context"] = context
    if not t.interactive or a.intent not in {"greeting", "unsupported_request", "official_approval_request"}:
        t.pending_field = t.pending_question = ""
        t.confirmation_fields = []
        t.pending_percentage = None
    t.documents = a.document_states
    for key in getattr(result, "conflict_fields", ()):
        if key in LABELS:
            t.conflicting_facts[key] = {}
    decision = interpret_income(t.current_message)
    if decision.status == "absent" and pending_income and re.match(r"^(?:[$₹£€]|USD|Rs\.?|INR|\d)",t.current_message,re.I):
        decision = interpret_income("income " + t.current_message)
    if decision.status in {"unsupported", "ambiguous"} or (
            decision.status in {"unknown","invalid"} and not t.incoming and not t.documents
            and not re.search(r"\bunknown\b|पता नहीं|pata nahi", t.current_message, re.I)
            and re.search(r"\d|unknown|unclear|saa?lana|lakh|लाख", t.current_message, re.I)):
        proposal = {}
        n = decision.candidate
        if n and n.currency == "conflict":
            proposal = {"currency_candidate": n.amount}
            if n.owner:
                proposal["income_owner"] = n.owner
            if n.period:
                proposal["income_period"] = n.period
            if n.approximate:
                proposal["income_approximate"] = True
        t.conflicting_facts["income_amount"] = proposal
        t.confirmed_facts.discard("income_amount")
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
    if t.operation == "spoken_confirm":
        t.confirmed_facts.update(t.incoming)
        t.invalidate_assessments()
        if not t.public_discovery:
            return spoken.resume(t)
    if (t.previous_question_field == "status_candidate" and t.operation == "status"
            and "student_status" in t.incoming and not t.conflicting_facts):
        t.confirmed_facts.add("student_status")
    if (t.interactive or not t.development) and t.current_intent == "education_financial_assistance" and not t.conflicting_facts:
        t.support_requested = True
    if (t.income_draft and t.changed and not t.conflicting_facts and not t.public_discovery
            and not t.certificate_stage and not t.public_switch):
        t.invalidate_assessments()
        return spoken.prompt(t, acknowledged=True)
    if t.changed or t.conflicting_facts or t.operation:
        t.invalidate_assessments()
    if t.correction and t.changed and t.selected_service_id and t.knowledge_pack_id:
        # Policy citations remain valid; only invalidate links tied to the corrected fields.
        affected = {sid for rule in get_service_rules(t.selected_service_id)
                    if FIELD.get(rule["field"], rule["field"]) in t.changed for sid in rule["source_ids"]}
        t.evidence_references = [ref for ref in t.evidence_references if ref[0] not in affected]
        t.retrieved_source_ids = [sid for sid in t.retrieved_source_ids if sid not in affected]
    if t.conflicting_facts:
        if t.interactive and t.conflicting_facts.keys() & {"income_amount", "beneficiary"}:
            interactive.drop_selection(t)
        if (t.development and t.selected_service_id and t.knowledge_mode == "demo"
                and "beneficiary" not in t.conflicting_facts):
            observe(t, {d["document_id"]: d for d in get_service_documents(t.selected_service_id)})
        clarify(t)
        return "finalize"
    if t.percentages and not any(p.kind in RESULTS for p in t.percentages) and t.current_intent not in INQUIRIES:
        if len(t.percentages) == 1 and t.percentages[0].kind == "ambiguous":
            t.pending_percentage = t.percentages[0].mention.value
            ask_percentage(t)
            return "finalize"
        if any(p.kind in {"invalid", "ambiguous"} for p in t.percentages):
            ask(t, "", local(t, "What does each percentage refer to?", "प्रतिशत किस बारे में है?",
                             "Percentage kis baare mein hai?"), "percentage_meaning")
            return "finalize"
    if route := scholarships.after_merge(t):
        return route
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
    if (not t.development and not t.selected_service_id and t.support_requested
            and t.current_intent == "education_financial_assistance"
            and (t.knowledge_mode != "approved" or not config.KNOWLEDGE_PACK_PATH)
            and not (t.collected_facts.get("education_stage") or t.collected_facts.get("course"))):
        preparation.review(t, limit=True)
        t.workflow_status = "knowledge_unavailable"
        return "finalize"
    if (t.collected_facts.get("education_stage") or t.collected_facts.get("course")) and (
            t.development or t.knowledge_mode != "approved" or not config.KNOWLEDGE_PACK_PATH):
        t.selected_service_id = None
        t.candidate_service_ids.clear()
        t.required_fields.clear()
        t.missing_fields.clear()
        t.retrieved_source_ids.clear()
        t.evidence_references.clear()
        t.invalidate_assessments()
        t.response_type = t.workflow_status = "knowledge_unavailable"
        t.assistant_response = local(t,
            "I don’t have approved information on college scholarships, so I can’t recommend a scheme or assess eligibility.",
            "मेरे पास कॉलेज की छात्रवृत्तियों की स्वीकृत जानकारी नहीं है। मैं कोई योजना या पात्रता नहीं बता सकता।",
            "College scholarships ki approved jaankari nahi hai. Main scheme suggest ya eligibility assess nahi kar sakta.")
        return "finalize"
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
        report = t.matched_policy or evaluate_service_requirements(t.selected_service_id, t.collected_facts,
            conflicts=t.assessment_conflicts(),
            development=t.development)
    except (KnowledgeUnavailableError, ValueError, OSError):
        return unavailable(t)
    if any(r.knowledge_version != t.knowledge_pack_version or r.knowledge_pack_id != t.knowledge_pack_id
           for r in report.requirements):
        return unavailable(t)
    if t.development:
        try:
            assess_documents(t, report, t.assessment_conflicts())
        except KnowledgeUnavailableError:
            return unavailable(t)
    t.requirement_assessments = report.requirements
    t.policy_missing_fields = get_missing_policy_facts(report)
    t.unresolved_requirements = get_unresolved_requirements(report)
    t.applicable_exceptions = report.summary.applicable_exceptions
    t.assessed_knowledge_version = t.knowledge_pack_version
    t.assessment_status_summary = report.summary
    t.assessment_evidence_ids = report.summary.supporting_source_ids
    if t.interactive:
        return "question"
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
    if t.interactive and interactive.check_answer(t):
        return "finalize"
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
    if not t.development and not t.selected_service_id and not t.error and not t.conflicting_facts:
        if t.previous_question_field in recovery.STATUS and t.operation in {"status","defer"}:
            preparation.review(t)
            return "finalize"
        if t.operation == "confirm" and t.support_requested:
            preparation.prompt(t, "actions", local(t, "Confirmed.", "पुष्टि हो गई।", "Confirm ho gaya."))
            return "finalize"
        if t.operation == "deny" and t.support_requested:
            preparation.prompt(t, "edit_details")
            return "finalize"
        if t.operation in {"period", "owner", "number"} and t.incoming:
            if "income_period" in t.incoming and "income_owner" not in t.collected_facts:
                preparation.prompt(t, "income_owner")
            else:
                field = "income_amount" if "income_amount" in t.collected_facts and t.operation != "number" else next(iter(t.incoming))
                confirm(t, field)
            return "finalize"
        if t.operation == "defer" and t.support_requested:
            preparation.prompt(t, "actions")
            return "finalize"
        if t.previous_question_field in preparation.MENU and not t.changed and not t.operation and not t.percentages:
            preparation.prompt(t, "actions", local(t, "Please rephrase or choose an option.",
                "दोबारा बताएं या विकल्प चुनें।", "Phir se batayein ya option chunein."))
            t.clarification_required = True
            t.response_type = "clarification"
            return "finalize"
    if t.operation == "repeat":
        return "finalize"
    if t.operation == "ambiguous":
        ask(t, t.pending_field, local(t, "What does that refer to?", "यह किसके बारे में है?", "Yeh kis baare mein hai?"),
            "missing_context")
    elif t.operation == "deny":
        ask(t, "", local(t, "What should I correct?", "क्या सुधारना है?", "Kya correct karna hai?"), "correction")
    elif t.operation == "meaning" and "marks_percentage" in t.incoming:
        confirm(t, "marks_percentage")
    elif t.operation or not t.assistant_response:
        t.assistant_response = local(t, "Noted.", "ठीक है।", "Theek hai.")
        t.response_type = "confirmation" if t.operation == "confirm" else "acknowledgement"
        if t.operation in {"resolve", "number"} and t.incoming:
            t.assistant_response += " " + describe(t, t.incoming)
    elif t.current_intent in {"provide_information", "correct_information", "unknown"} and not t.error:
        key = next((k for k in ("marks_percentage", "income_amount", *LABELS) if k in t.changed and k in t.collected_facts), None)
        if key:
            confirm(t, key)
        elif t.percentages and not any(p.kind in RESULTS for p in t.percentages):
            t.assistant_response = acknowledge_percentage(t)
        elif t.changed == {"document_statuses"}:
            t.response_type = "acknowledgement"
            t.assistant_response = local(t, "I’ve noted the document details.", "दस्तावेज़ों की जानकारी दर्ज कर ली है।",
                                         "Document ki details note kar li hain.")
        elif t.current_intent == "provide_information" and not t.documents:
            t.assistant_response = local(t, "Noted.", "ठीक है।", "Theek hai.")
    return "finalize"


def finalize(t):
    if not t.interactive and not (t.public_discovery and t.response_type == "authority_boundary") and (t.response_type in {"greeting", "authority_boundary", "unsupported_request"} or
                              (t.response_type == "information_summary" and not t.selected_service_id)):
        t.confirmation_fields.clear()
        t.pending_field = t.pending_question = ""
        t.pending_percentage = None
    if t.response_type == "confirmation":
        t.clarification_required = False
        t.clarification_reason = ""
    if t.response_type == "greeting" and (t.development or t.turn_id > 1) and not (t.interactive and t.pending_question):
        t.assistant_response += local(t, " What do you need help with?", " आपको किस विषय में मदद चाहिए?",
                                      " Aapko kis cheez mein help chahiye?")
    if t.interactive:
        interactive.finish(t)
    elif t.development:
        t.assistant_response = local(t, "[Fictional demo] ", "[काल्पनिक डेमो] ", "[Fictional demo] ") + t.assistant_response
        t.processing_route = "development_demo"
    if t.interactive:
        t.completed_stages.update(t.nodes)
    if t.response_type not in {"authority_boundary", "greeting"} and t.selected_service_id:
        t.current_stage = t.response_type
    t.completed_stages.add(t.current_stage)
    return "end"
