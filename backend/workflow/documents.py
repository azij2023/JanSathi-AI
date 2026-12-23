"""Bridge scoped aliases to short-lived self-reports in the offline workflow."""
import re

from backend.documents.checklist import build_checklist
from backend.documents.resolver import get_candidate_documents
from backend.documents.schemas import DocumentObservation
from backend.intelligence.deterministic_extraction import INCOME_PROOF_ALIASES, extract_document_states
from .questions import ask, local


def names(doc):
    aliases = {name for group in doc["aliases"].values() for name in group} | set(doc["document_name"].values())
    if "income certificate" in aliases:
        aliases.update(INCOME_PROOF_ALIASES)
    return aliases | {name.replace("प्रमाण पत्र", "प्रमाणपत्र") for name in aliases}


def canonical(doc):
    return next(iter(doc["aliases"].get("en", [])), doc["document_name"]["en"])


def scoped_patterns(docs):
    owners = {}
    for doc in docs.values():
        for name in names(doc):
            owners.setdefault(name.casefold(), set()).add(canonical(doc))
    # Match the longest name first so "guardian bank proof" cannot assert bank proof.
    terms = sorted(owners, key=lambda name: (-len(name), name))
    return owners, re.compile(r"(?<!\w)(?:" + "|".join(map(re.escape, terms)) + r")(?!\w)", re.I)


def observe(t, docs):
    if t.operation == "document":
        states, conflicts = t.documents, {}
    else:
        owners, pattern = scoped_patterns(docs)
        matches = list(pattern.finditer(t.current_message))
        mentions = [(next(iter(owners[m[0].casefold()])), m)
                    for m in matches if len(owners[m[0].casefold()]) == 1]
        states, uncertain, conflicts = extract_document_states(t.current_message, mentions)
        for mention in uncertain:
            t.deferred_fields.add("document:" + mention.value)
    for key, status in states.items():
        old = t.document_statuses.get(key)
        if status == "unknown":
            if "document:" + key in t.deferred_fields:
                t.document_statuses[key] = status
            continue
        if (old in {"available", "missing"} and status in {"available", "missing"} and old != status
            and not t.correction and t.operation != "document" and not re.search(
                r"lost|no longer|received|got|mil gay|kho gay|खो ग|मिल ग|now", t.current_message, re.I)):
            t.document_conflicts[key] = status
        else:
            t.document_statuses[key] = status
            t.document_conflicts.pop(key, None)
        t.deferred_fields.discard("document:" + key)
        t.uncertain_facts.discard("document:" + key)
        t.changed.add("document_statuses")
    t.document_conflicts.update(conflicts)
    t.document_ids.update({canonical(doc): key for key, doc in docs.items()
                           if canonical(doc) in states and canonical(doc) in t.document_statuses})


def assess_documents(t, report, conflicts):
    docs = get_candidate_documents(report.service_id)
    observe(t, docs)
    t.document_checklist = checklist_for_state(t, report, conflicts, docs, development=True)


def checklist_for_state(t, report, conflicts, docs, *, development):
    observations = []
    for key, doc in docs.items():
        name = canonical(doc)
        if t.document_ids.get(name, key) != key:
            # The pack may have reused an old display label for a different proof.
            continue
        observations.append(DocumentObservation(document_id=key,
            citizen_reported_status=t.document_statuses.get(name, "unknown"),
            conflicting_status=t.document_conflicts.get(name), deferred="document:" + name in t.deferred_fields))
    return build_checklist(report, t.collected_facts, observations, development=development,
                           conflicts=conflicts, deferred=t.deferred_fields)


def ask_document(t, doc, conflict=False):
    name = canonical(doc)
    prompt = local(t, f"Do you have {name}?", f"क्या आपके पास {doc['document_name']['hi']} है?",
                   f"Kya aapke paas {name} hai?")
    if t.interactive and t.previous_question_field == "document:" + name and not conflict:
        prompt = local(t, f"For {name}, say yes, no, pending or skip.",
                       f"{doc['document_name']['hi']} के लिए हाँ, नहीं, लंबित या पता नहीं कहें।",
                       f"{name} ke liye haan, nahi, pending ya skip bol sakte hain.")
    ask(t, "document:" + name, prompt, "conflicting_reports" if conflict else "")


def prepare_document_summary(t):
    checklist = t.document_checklist
    if not checklist:
        return
    action = checklist.primary_action
    docs = get_candidate_documents(checklist.service_id)
    if action.code == "clarify":
        ask_document(t, docs[action.document_id], True)
        return
    if t.response_type != "information_summary":
        return
    summary = t.assistant_response
    metric = checklist.readiness.document_readiness
    counts = f"{metric.numerator}/{metric.denominator}"
    summary += local(t, " Self-reported documents ", " बताए गए दस्तावेज़ ", " Bataye gaye documents ") + counts
    if metric.unresolved:
        summary += local(t, " (provisional)", " (अस्थायी)", " (provisional)")
    if action.code == "ask":
        # Preserve the fact-summary turn while binding exactly one contextual answer.
        status = t.workflow_status
        ask_document(t, docs[action.document_id])
        t.assistant_response = summary + ". " + t.pending_question
        t.response_type, t.workflow_status = "information_summary", status
    else:
        label = action.label[t.preferred_language]
        if action.document_id:
            doc = docs[action.document_id]
            label += " — " + doc["document_name"]["hi" if t.preferred_language == "hi" else "en"]
        t.assistant_response = summary + ". " + label + "." + local(t,
            " No approved next steps are available.", " स्वीकृत अगले कदम उपलब्ध नहीं हैं।",
            " Approved next steps available nahi hain.")
        if action.code == "review":
            t.escalation_required, t.escalation_reason = True, "document_review"
        if metric.unresolved or metric.numerator < metric.denominator:
            t.workflow_status = "incomplete"
