from backend.knowledge.graph_queries import get_service_actions
from backend.policy.conditions import FIELD, evaluate_applicability
from backend.policy.dependencies import fields
from backend.policy.schemas import Truth
from .explanations import citations
from .schemas import RecommendedAction

LABELS = {
    "clarify": ("Clarify conflicting reports", "विरोधी जानकारी स्पष्ट करें", "Conflicting details clear karein"),
    "review": ("Request authorized review", "अधिकृत समीक्षा लें", "Authorized review lein"),
    "collect": ("Clarify applicability", "ज़रूरी जानकारी दें", "Details clear karein"),
    "ask": ("Confirm availability", "उपलब्धता बताएं", "Availability batayein"),
    "alternative": ("Use the permitted alternative", "अनुमत विकल्प देखें", "Allowed alternative dekhein"),
    "missing": ("Review missing proof", "छूटा प्रमाण देखें", "Missing proof dekhein"),
    "expired": ("Review expired proof", "समाप्त अवधि वाला प्रमाण देखें", "Expired proof dekhein"),
    "pending": ("Record pending status", "लंबित स्थिति दर्ज करें", "Pending status note karein"),
    "incomplete": ("Keep an incomplete checklist", "अधूरी सूची रखें", "Incomplete list rakhein"),
    "summary": ("Review the document summary", "दस्तावेज़ सारांश देखें", "Document summary dekhein"),
}


def recommend_document_action(items, service, facts, deferred):
    context = {**facts, **{i.document_id: i.citizen_reported_status for i in items}}
    records = [a for a in get_service_actions(service)
               if evaluate_applicability(a, context).truth == Truth.TRUE]
    actions = []
    seen = set()
    collected = set()

    def add(code, item=None, target=None, field=None):
        key = target or (item.document_id if item else None)
        if (code, key, field) in seen:
            return
        seen.add((code, key, field))
        refs = list(item.evidence_references) if item else []
        if code == "summary":
            refs = list({r.direct_for: r for i in items for r in i.evidence_references}.values())
        if item:
            refs.extend(r for a in item.alternatives if a.document_id == key for r in a.evidence_references)
        action_id = None
        for a in records:
            action_type = {"missing": "obtain_document", "review": "request_human_review",
                           "summary": "prepare_mock_application"}.get(code)
            if a["action_type"] != action_type or (
                code == "missing" and key not in fields(a.get("applicable_when"))
            ):
                continue
            evidence = citations(service, "action", a["action_id"])
            if evidence:
                refs.extend(evidence)
                action_id = a["action_id"]
                break
        action = RecommendedAction(code=code, document_id=key, field=field, action_id=action_id,
            label=dict(zip(("en", "hi", "hinglish"), LABELS[code])),
            supporting_source_ids=sorted({r.source_id for r in refs}), evidence_references=refs)
        if code != "collect" or field not in collected:
            actions.append(action)
        if code == "collect":
            collected.add(field)
        if item and not item.recommended_next_action:
            item.recommended_next_action = action

    for item in items:
        outcome = item.fulfilment_status
        if not item.mandatory or outcome in {"EXEMPT", "NOT_APPLICABLE", "SATISFIED_DIRECTLY"}:
            continue
        if item.conflicting_status and not item.deferred:
            add("clarify", item)
        elif item.human_review_required:
            add("review", item)
        elif item.accepted_alternative_id:
            add("alternative", item, item.accepted_alternative_id)
        else:
            for name in item.missing_information:
                field = FIELD.get(name, name)
                if field not in deferred:
                    add("collect", item, field=field)
            if item.applicable and not item.clarification_required:
                for doc in [item, *(a for a in item.alternatives if a.applicability_status == Truth.TRUE)]:
                    if not doc.deferred:
                        if doc.conflicting_status:
                            add("clarify", item, doc.document_id)
                        elif doc.citizen_reported_status == "unknown":
                            add("ask", item, doc.document_id)
                if outcome in {"MISSING", "EXPIRED", "PENDING"}:
                    add(outcome.lower(), item)
            if not item.recommended_next_action:
                add("incomplete", item)
    if not actions:
        add("summary" if items else "incomplete")
    return sorted(actions, key=lambda a: list(LABELS).index(a.code))
