"""Provisional requirement assessments. Never aggregate into an eligibility result."""
from collections import Counter
from decimal import Decimal, InvalidOperation, localcontext
from functools import lru_cache

from backend.knowledge import graph_queries as graph
from backend.knowledge.graph_builder import _shared
from backend.knowledge.loader import KnowledgeUnavailableError
from .conditions import FIELD, combine, evaluate_applicability, evaluate_condition
from .exceptions import evaluate_exception, effective_status
from .explanations import ACTION
from .operators import NUMERIC, evaluate_operator, missing, normalize_number, number, typed, unknown
from .schemas import (ConditionEvaluation, EvaluationSummary, EvidenceReference, RequirementAssessment,
                      RuleEvaluation, ServiceAssessment, Status as S, Truth as T)


def _status(result):
    if result.truth == T.TRUE:
        return S.APPEARS_SATISFIED
    if result.truth == T.FALSE:
        return S.APPEARS_UNSATISFIED
    reasons = set(result.reasons)
    if reasons - {"missing", "conflict", "invalid_input", "approximate", "income_scope", "unit_mismatch"}:
        return S.HUMAN_REVIEW
    return S.INFORMATION_MISSING if reasons == {"missing"} else S.CLARIFICATION_REQUIRED


def _value(field, facts):
    return facts.get(field, facts.get(FIELD.get(field, field)))


def _prepare(field, facts, conflicts, kind, unit):
    value = _value(field, facts)
    alias = FIELD.get(field, field)
    if field in conflicts or alias in conflicts or (alias != field and alias in facts and field in facts
                                                    and facts[field] != facts[alias]):
        return None, None, unknown("conflict", field)
    if missing(value):
        return None, None, unknown("missing", field)
    if kind == "unknown":
        return None, None, unknown("unsupported_semantics")
    conversion = None
    try:
        if kind in NUMERIC:
            value = normalize_number(value, unit)
        value = typed(value, kind)
        if field == "annual_family_income":
            if unit != "INR_per_year":
                return None, None, unknown("unsupported_unit")
            if value < 0:
                return None, None, unknown("invalid_input")
            if {"income_owner", "income_period", "income_approximate"} & set(conflicts):
                return None, None, unknown("conflict", field)
            if facts.get("income_approximate") is not None and type(facts["income_approximate"]) is not bool:
                return None, None, unknown("invalid_input")
            if facts.get("income_approximate"):
                return None, None, unknown("approximate")
            canonical = field in facts
            owner = facts.get("income_owner", "family" if canonical else None)
            period = facts.get("income_period", "annual" if canonical else None)
            if owner != "family":
                return None, None, unknown("income_scope")
            if period == "monthly" and not canonical and facts.get("conversion_confirmed") is True:
                value *= 12
                conversion = "confirmed_monthly_family_x12"
            elif period != "annual":
                return None, None, unknown("income_scope")
        if field == "previous_marks":
            if facts.get("marks_context", "previous") != "previous":
                return None, None, unknown("invalid_input")
            if unit != "percent":
                return None, None, unknown("unsupported_unit")
            if not 0 <= value <= 100:
                return None, None, unknown("invalid_input")
    except (ValueError, InvalidOperation, TypeError):
        return None, None, unknown("invalid_input")
    return value, conversion, None


def evaluate_rule(rule, facts, conflicts=(), data_type="numeric"):
    field, op, expected, unit = rule["field"], rule["operator"], rule.get("expected_value"), rule.get("unit")
    with localcontext() as ctx:
        ctx.prec = 64
        value, conversion, error = _prepare(field, facts, conflicts, data_type, unit)
        check = error or evaluate_operator(op, value, expected, field=field, data_type=data_type, unit=unit,
                                            actual_unit=facts.get(field + "_unit", facts.get(FIELD.get(field, field) + "_unit")))
        result = RuleEvaluation(**check.model_dump(), rule_id=rule["rule_id"], field=field,
                                operator=op, expected_value=expected, unit=unit, normalized_value=value,
                                conversion=conversion)
        if check.truth != T.UNKNOWN and isinstance(value, Decimal) and op in {"lt", "lte", "gt", "gte", "between"}:
            if op == "between":
                if number(expected[0]) < value < number(expected[1]):
                    return result
                bound = expected[0] if value <= number(expected[0]) else expected[1]
            else:
                bound = expected
            result.compared_bound = number(bound)
            result.difference = value - result.compared_bound
            result.difference_unit = "percentage_points" if unit == "percent" else unit
        return result


def get_requirement_evidence(service_id, requirement_id):
    """Internal authorized caller can inspect unchanged source wording and paths."""
    return graph.trace_evidence(service_id, "requirement", requirement_id)


@lru_cache(maxsize=512)
def _references(g, kind, raw, service):
    trace = graph.trace_evidence(service, kind, raw)
    if trace["status"] != "available" or any(trace[k] != g.graph[k] for k in g.graph):
        return ()
    return tuple(EvidenceReference(direct_for=f"{kind}:{raw}", **{k: s[k] for k in (
        "source_id", "document_id", "document_title", "page_number", "section_id", "fictional")})
        for s in trace["sources"] if s["original_text"].strip() and s["fictional"] == g.graph["fictional"])


def _refs(node):
    g = _shared()
    key = node["node_id"]
    if key not in g or any(node.get(k) != v for k, v in g.nodes[key].items()):
        return []
    refs = _references(g, node["node_type"], node["original_record_id"], node["service_id"])
    return [r.model_copy() for r in refs] if {r.source_id for r in refs} == set(node["source_ids"]) else []


def _base(req, rules, facts, conflicts):
    field = req["field_name"]
    app = evaluate_applicability(req, facts, conflicts)
    if app.truth != T.TRUE:
        return app, [], app, S.NOT_APPLICABLE if app.truth == T.FALSE else _status(app)
    checks = [evaluate_rule(r, facts, conflicts, req["data_type"]) for r in rules]
    parts = list(checks)
    if req.get("condition") is not None:
        parts.append(evaluate_condition(req["condition"], facts, conflicts))
    if not parts:
        _, _, error = _prepare(field, facts, conflicts, req["data_type"], None)
        result = error or unknown("no_executable_rule")
    elif len(parts) == 1:
        result = parts[0]
    else:
        result = combine(req.get("rule_combination"), parts)
    return app, checks, result, _status(result)


def evaluate_requirement(req, rules, facts, exceptions=(), conflicts=()):
    rid, field = req["requirement_id"], req["field_name"]
    app, checks, result, base = _base(req, rules, facts, conflicts)
    related = [e for e in exceptions if rid in e.affected_requirement_ids] if app.truth == T.TRUE else []
    status, reason = effective_status(base, related) if related else (base, "")
    refs = _refs(req)
    expected_ids = {v for _, v, k in _shared().out_edges(req["node_id"], keys=True) if k == "GOVERNED_BY"}
    valid = bool(refs) and expected_ids == {rule["node_id"] for rule in rules}
    for rule in rules:
        direct = _refs(rule)
        valid &= bool(direct) and rule["requirement_id"] == rid and rule["service_id"] == req["service_id"]
        refs.extend(direct)
    for e in related:
        valid &= bool(e.evidence_references) and all(
            ref.direct_for == "exception:" + e.exception_id for ref in e.evidence_references)
        refs.extend(e.evidence_references)
    if not valid:
        status, reason = S.HUMAN_REVIEW, "missing_or_inconsistent_evidence"
        base = S.HUMAN_REVIEW
    diagnostics = [result, *(e.evaluation for e in related if e.evaluation.truth == T.UNKNOWN)]
    missing_keys = sorted({f for d in diagnostics for f in d.missing_fields})
    conflicting = sorted({f for d in diagnostics for f in d.conflicting_fields})
    return RequirementAssessment(
        requirement_id=rid, service_id=req["service_id"], field_name=field,
        rule_ids=[r["rule_id"] for r in rules], rules=checks,
        citizen_value=_value(field, facts), normalized_value=checks[0].normalized_value if checks else None,
        required_condition=req.get("condition"), applicable_when=req.get("applicable_when"),
        applicability_status=app.truth, original_status=base, assessment_status=status,
        missing_fields=[] if status == S.NOT_APPLICABLE else missing_keys,
        conflicting_fields=conflicting, exception_ids=[e.exception_id for e in related],
        supporting_source_ids=sorted({r.source_id for r in refs}), evidence_references=refs,
        explanation_code=reason or next(iter(result.reasons), status.value),
        explanation_parameters={"field": field, "reasons": [v for d in diagnostics for v in d.reasons],
                                "combination": req.get("rule_combination")},
        recommended_next_action=ACTION.get(status, "none"), knowledge_pack_id=req["knowledge_pack_id"],
        knowledge_version=req["knowledge_version"])


def evaluate_service_requirements(service_id, facts, *, conflicts=(), development=False):
    g = _shared()
    if g.graph["knowledge_mode"] != ("demo" if development else "approved"):
        raise KnowledgeUnavailableError("No permitted policy pack")
    service = graph.get_node_summary("service", service_id)
    if not service or service["active_status"] != "active":
        raise KnowledgeUnavailableError("Unknown or inactive service")
    exceptions = [evaluate_exception(e, facts, conflicts, _refs(e)) for e in graph.get_service_exceptions(service_id)]
    requirements = [evaluate_requirement(req, graph.get_requirement_rules(req["requirement_id"]),
                                         facts, exceptions, conflicts)
                    for req in graph.get_service_requirements(service_id)]
    counts = Counter(r.assessment_status for r in requirements)
    summary = EvaluationSummary(total=len(requirements), counts={s: counts[s] for s in S},
        applicable=sum(r.applicability_status == T.TRUE and r.assessment_status != S.NOT_APPLICABLE for r in requirements),
        applicable_exceptions=[e.exception_id for e in exceptions if e.evaluation.truth == T.TRUE and e.evidence_references],
        supporting_source_ids=sorted({s for r in requirements for s in r.supporting_source_ids}),
        next_action=next((ACTION[s] for s in (S.CLARIFICATION_REQUIRED, S.INFORMATION_MISSING, S.HUMAN_REVIEW)
                          if counts[s]), "none"))
    return ServiceAssessment(service_id=service_id, requirements=requirements, exceptions=exceptions, summary=summary)


def get_missing_policy_facts(report):
    return sorted({f for r in report.requirements for f in r.missing_fields})


def get_unresolved_requirements(report):
    return [r.requirement_id for r in report.requirements if r.assessment_status in ACTION]
