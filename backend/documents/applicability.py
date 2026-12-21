from backend.policy.conditions import combine, evaluate_applicability
from backend.policy.dependencies import fields
from backend.policy.schemas import ConditionEvaluation, Status, Truth as T
from .schemas import DocumentApplicability


def evaluate_document_applicability(obligation, report, facts, conflicts):
    linked = [r for r in report.requirements if r.requirement_id in obligation.associated_requirement_ids]
    exceptions = [e for e in report.exceptions if obligation.document_id in e.affected_document_ids]
    direct = {ref.direct_for for ref in obligation.evidence_references}
    valid = ("document:" + obligation.document_id in direct and
             all("requirement:" + r.requirement_id in direct and
                 r.explanation_code != "missing_or_inconsistent_evidence" for r in linked) and
             all("exception:" + e.exception_id in direct and e.evidence_references for e in exceptions))
    condition = evaluate_applicability({"applicable_when": obligation.applicable_when}, facts, conflicts)
    if linked:
        # One explicit service-document edge. Keep the individual requirement branches.
        branches = [ConditionEvaluation(truth=r.applicability_status,
                    missing_fields=r.missing_fields, conflicting_fields=r.conflicting_fields) for r in linked]
        condition = combine("all", [condition, combine("any", branches)])
    result = DocumentApplicability(
        applicability_status=condition.truth, exceptions=exceptions,
        exception_ids=[e.exception_id for e in exceptions],
        requirement_statuses={r.requirement_id: r.assessment_status for r in linked},
        requirement_conditions={r.requirement_id: r.applicable_when for r in linked},
        requirement_applicability={r.requirement_id: r.applicability_status for r in linked})
    if not valid:
        result.human_review_required = True
        return result
    if condition.truth == T.FALSE:
        return result
    active = [e for e in exceptions if e.evaluation.truth == T.TRUE]
    pending = [e for e in exceptions if e.evaluation.truth == T.UNKNOWN]
    needed = set(condition.missing_fields + condition.conflicting_fields)
    if condition.truth == T.UNKNOWN and set(condition.reasons) & {"income_scope", "approximate", "invalid_input"}:
        needed.update(fields(obligation.applicable_when))
    if len(active) > 1 or (active and pending):
        result.human_review_required = True
    elif active:
        rule = active[0]
        if rule.effect == "exempt":
            # A waiver of one linked branch cannot erase another live obligation.
            uncovered = [r for r in linked if r.requirement_id not in rule.affected_requirement_ids
                         and r.applicability_status != T.FALSE]
            if not uncovered:
                result.exempt = True
                needed.clear()
            elif all(r.applicability_status == T.UNKNOWN for r in uncovered):
                result.applicability_status = T.UNKNOWN
                needed.update(f for r in uncovered for f in r.missing_fields)
        elif rule.effect != "alternative_document":
            result.human_review_required = True
    else:
        for rule in pending:
            if rule.effect == "alternative_document":
                continue
            if rule.effect == "exempt":
                if any(r.requirement_id not in rule.affected_requirement_ids and r.applicability_status == T.TRUE
                       for r in linked):
                    continue
                result.applicability_status = T.UNKNOWN
            needed.update(rule.evaluation.missing_fields + rule.evaluation.conflicting_fields)
            result.clarification_required = True
    if not result.exempt and (result.applicability_status == T.UNKNOWN or result.clarification_required):
        result.clarification_required = True
        if not needed:
            result.human_review_required = True
    if any(r.assessment_status == Status.NOT_APPLICABLE and r.applicability_status == T.TRUE
           and not set(r.exception_ids).intersection(result.exception_ids) for r in linked):
        result.human_review_required = True
    result.missing_information = sorted(needed)
    return result
