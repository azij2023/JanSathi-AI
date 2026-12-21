from .conditions import evaluate_condition
from .schemas import ExceptionAssessment, Truth, Status


def exception_effect(record):
    return record.get("effect") or ("alternative_document" if record.get("alternative_document_ids") else "review")


def evaluate_exception(record, facts, conflicts=(), references=()):
    return ExceptionAssessment(
        exception_id=record["exception_id"], condition=record["condition"],
        evaluation=evaluate_condition(record["condition"], facts, conflicts), effect=exception_effect(record),
        affected_requirement_ids=record.get("affected_requirement_ids", []),
        affected_document_ids=record.get("affected_document_ids", []),
        alternative_requirement_ids=record.get("alternative_requirement_ids") or [],
        alternative_document_ids=record.get("alternative_document_ids", []),
        evidence_references=list(references))


def effective_status(base, exceptions):
    active = [e for e in exceptions if e.evaluation.truth == Truth.TRUE]
    pending = [e for e in exceptions if e.evaluation.truth == Truth.UNKNOWN]
    if len(active) > 1 or active and pending:
        return Status.HUMAN_REVIEW, "ambiguous_precedence"
    if active:
        e = active[0]
        if e.effect == "exempt" and e.affected_requirement_ids and not (
            e.alternative_document_ids or e.alternative_requirement_ids
        ):
            return Status.NOT_APPLICABLE, "explicit_exemption"
        if e.effect == "alternative_document" and e.alternative_document_ids:
            return base, "document_alternative_only"
        return Status.HUMAN_REVIEW, "review_exception"
    if pending:
        if any(set(e.evaluation.reasons) - {"missing", "conflict", "invalid_input"} for e in pending):
            return Status.HUMAN_REVIEW, "exception_semantics"
        if any(e.evaluation.conflicting_fields or "invalid_input" in e.evaluation.reasons for e in pending):
            return Status.CLARIFICATION_REQUIRED, "exception_uncertain"
        return Status.INFORMATION_MISSING, "exception_unknown"
    return base, ""
