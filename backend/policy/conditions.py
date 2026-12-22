"""Strong Kleene logic with a bounded tree and diagnostic children."""
from .operators import evaluate_operator, unknown
from .schemas import ConditionEvaluation, Truth

FIELD = {"annual_family_income": "income_amount", "previous_marks": "marks_percentage"}


def combine(mode, children):
    if mode not in ("all", "any") or not children:
        return unknown("unsupported_semantics")
    decisive = Truth.FALSE if mode == "all" else Truth.TRUE
    other = Truth.TRUE if mode == "all" else Truth.FALSE
    values = {c.truth for c in children}
    truth = decisive if decisive in values else Truth.UNKNOWN if Truth.UNKNOWN in values else other
    diagnostics = {name: sorted({v for c in children for v in getattr(c, name)})
                   for name in ("reasons", "missing_fields", "conflicting_fields")} if truth == Truth.UNKNOWN else {}
    return ConditionEvaluation(truth=truth, children=children, **diagnostics)


def evaluate_condition(expr, facts, conflicts=(), depth=0):
    if depth >= 12:
        return unknown("depth_limit")
    if hasattr(expr, "model_dump"):
        expr = expr.model_dump(exclude_none=True)
    if not isinstance(expr, dict):
        return unknown("invalid_policy")
    for mode in ("all", "any"):
        if mode in expr:
            items = expr[mode]
            if len(expr) != 1 or not isinstance(items, list) or not items:
                return unknown("invalid_policy")
            return combine(mode, [evaluate_condition(i, facts, conflicts, depth+1) for i in items])
    field = expr.get("field")
    if not isinstance(field, str) or not field or expr.keys() - {"field", "operator", "value"}:
        return unknown("invalid_policy")
    if field in conflicts or FIELD.get(field) in conflicts:
        return unknown("conflict", field)
    alias = FIELD.get(field, field)
    if alias != field and field in facts and alias in facts and facts[field] != facts[alias]:
        return unknown("conflict", field)
    value = facts.get(field, facts.get(alias))
    if field == "previous_marks" and facts.get("marks_context", "previous") != "previous":
        return unknown("invalid_input", field)
    if field == "annual_family_income" and value is not None:
        if facts.get("income_approximate"):
            return unknown("approximate", field)
        if facts.get("income_owner", "family" if field in facts else None) != "family" or (
            facts.get("income_period", "annual" if field in facts else None) != "annual"
        ):
            return unknown("income_scope", field)
    return evaluate_operator(expr.get("operator"), value, expr.get("value"), field=field)


def evaluate_applicability(record, facts, conflicts=()):
    condition = record.get("applicable_when")
    return (ConditionEvaluation(truth=Truth.TRUE) if condition is None
            else evaluate_condition(condition, facts, conflicts))
