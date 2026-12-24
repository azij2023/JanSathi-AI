from backend.policy.conditions import FIELD
from backend.policy.explanations import explain
from backend.policy.schemas import Status, Truth
from .schemas import Action, Alternative, Document, Fact, MockApplication, Referral, Requirement
from .translations import FIELDS, label, local, name


def build_citizen_summary(state, lang, needed):
    values = state.collected_facts
    rows = []
    if state.support_requested:
        title, value = {"en": ("Support requested", "Education expenses"),
                        "hi": ("मांगी गई मदद", "पढ़ाई का खर्च"),
                        "hinglish": ("Maangi gayi madad", "Padhai ka kharch")}[lang]
        rows.append(Fact(field="support_requested", label=title, value=value,
                         status="confirmed" if "support_requested" in state.confirmed_facts else "self_reported",
                         pending="support_requested" in state.confirmation_fields))
    for key in FIELDS:
        if key not in values and key not in needed and key not in state.conflicting_facts:
            continue
        approximate = key == "income_amount" and bool(values.get("income_approximate"))
        status = ("conflicting" if key in state.conflicting_facts else "missing" if key not in values
                  else "approximate" if approximate else "uncertain" if key in state.uncertain_facts
                  else "confirmed" if key in state.confirmed_facts else "self_reported")
        rows.append(Fact(field=key, label=label(lang, key), value=values.get(key), status=status,
                         proposed=state.conflicting_facts.get(key, {}).get(key), approximate=approximate,
                         corrected=key in state.corrected_fields, pending=key in state.confirmation_fields))
    return rows


def _condition(rule, lang):
    op = {"gte": "≥", "lte": "≤", "gt": ">", "lt": "<", "eq": "=", "between": ""}.get(rule.operator, rule.operator)
    values = rule.expected_value if isinstance(rule.expected_value, list) else [rule.expected_value]

    def amount(v):
        digits, _, fraction = str(v).partition(".")
        groups = [digits[-3:]]
        digits = digits[:-3]
        while digits:
            groups.insert(0, digits[-2:])
            digits = digits[:-2]
        return "₹" + ",".join(groups) + ("." + fraction if fraction else "")

    if rule.unit == "INR_per_year":
        text = " – ".join(map(amount, values)) + " " + local(lang, "year")
    else:
        text = " – ".join(map(str, values)) + ("%" if rule.unit == "percent" else "")
    return f"{op} {text}".strip()


def build_requirement_summary(policy, records, lang, links):
    active = set(policy.summary.applicable_exceptions)
    return [Requirement(requirement_id=r.requirement_id, name=name(lang, records[r.requirement_id]["display_name"]),
        field=FIELD.get(r.field_name, r.field_name), citizen_value=r.citizen_value, normalized_value=r.normalized_value,
        condition=" · ".join(_condition(rule, lang) for rule in r.rules) or local(lang, "manual"),
        applicable_when=r.applicable_when, unit=r.rules[0].unit if r.rules else None,
        assessment_status=r.assessment_status, explanation=explain(r.assessment_status, lang),
        exception_ids=sorted(active.intersection(r.exception_ids)), sources=links(r.evidence_references))
        for r in policy.requirements]


def build_document_summary(checklist, requirements, lang, links):
    docs = {d.document_id: name(lang, d.document_name) for i in checklist.items for d in [i, *i.alternatives]}
    titles = {r.requirement_id: r.name for r in requirements}

    def action(a):
        target = label(lang, a.field) if a.field else docs.get(a.document_id)
        return Action(code=a.code, label=" · ".join(filter(None, [a.label[lang], target])),
                      document_id=a.document_id, field=a.field, action_id=a.action_id, sources=links(a.evidence_references))

    def observation(d):
        return dict(name=docs[d.document_id], document_id=d.document_id, citizen_reported_status=d.citizen_reported_status,
                    conflicting_status=d.conflicting_status, applicability_status=d.applicability_status,
                    human_review_required=d.human_review_required, sources=links(d.evidence_references))

    active = {e.exception_id for i in checklist.items for e in i.exceptions if e.evaluation.truth == Truth.TRUE}
    items = [Document(**observation(i), obligation_id=i.obligation_id, mandatory=i.mandatory,
        fulfilment_status=i.fulfilment_status, accepted_alternative_id=i.accepted_alternative_id,
        exception_ids=sorted(active.intersection(i.exception_ids)),
        recommended_action=action(i.recommended_next_action) if i.recommended_next_action else None,
        reason=", ".join(titles[k] for k in i.associated_requirement_ids) or local(lang, "required"),
        alternatives=[Alternative(**observation(a)) for a in i.alternatives if a.applicability_status != Truth.FALSE])
        for i in checklist.items if i.fulfilment_status != "NOT_APPLICABLE"]
    return items, [action(a) for a in [checklist.primary_action, *checklist.remaining_actions]]


def prioritize(requirements, actions, deferred, lang):
    # Keep the checklist order, inserting unresolved policy work before routine document follow-up.
    priority = []
    for status, code in [(Status.CLARIFICATION_REQUIRED, "clarify"), (Status.INFORMATION_MISSING, "collect"),
                         (Status.APPEARS_UNSATISFIED, "review")]:
        for row in requirements:
            if row.assessment_status == status and row.field not in deferred and not any(
                a.field == row.field for a in actions
            ):
                priority.append(Action(code=code, label=local(lang, code) + " · " + row.name,
                                       field=row.field, sources=row.sources))
    urgent = [a for a in actions if a.code in {"clarify", "review"}]
    return urgent + priority + [a for a in actions if a not in urgent]


def build_referral_summary(rows, items, lang):
    review = [r for r in rows if r.assessment_status in {Status.HUMAN_REVIEW, Status.APPEARS_UNSATISFIED}]
    review.extend(i for i in items if i.human_review_required)
    if review:
        return Referral(reasons=[r.name for r in review], limitation=local(lang, "destination"),
                        sources=list(dict.fromkeys(s for r in review for s in r.sources)))


def build_mock_application(meta, facts, items, action, referral):
    # Step 15 only binds a summary action ID to an applicable prepare_mock_application record.
    if meta.fictional and action.code == "summary" and action.action_id and meta.assessment_status == "assessed":
        return MockApplication(heading=local(meta.preferred_language, "mock"), warning=meta.warning,
            service_name=meta.service_name, fields={f.field: f.value for f in facts if f.value is not None},
            availability={i.document_id: i.citizen_reported_status for i in items},
            pending_review=referral.reasons if referral else [], sources=action.sources)


def build_spoken_summary(case):
    if case.public_scholarship:
        return case.public_scholarship.spoken + " " + case.authority_disclaimer
    m = case.metadata
    lang = m.preferred_language
    parts = [m.warning, m.service_name, case.limitation]
    pending = [r.name for r in case.requirements if r.assessment_status not in {
        Status.APPEARS_SATISFIED, Status.NOT_APPLICABLE}]
    missing = [i.name for i in case.checklist if i.mandatory and i.fulfilment_status == "MISSING"]
    for key, group in [("open", pending), ("missing", missing)]:
        if group:
            parts.append(local(lang, key) + " — " + ", ".join(group))
    parts.extend([case.primary_action.label, case.authority_disclaimer])
    return ". ".join(p.rstrip(".") for p in parts if p) + ("।" if lang == "hi" else ".")
