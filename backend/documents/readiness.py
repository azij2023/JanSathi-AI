from collections import Counter

from backend.policy.schemas import Status, Truth
from .schemas import DocumentReadinessSummary, Indicator


def indicator(n, d, unresolved):
    status = ("provisional" if d else "not_assessed") if unresolved else (
        "assessed" if d else "not_applicable")
    return Indicator(numerator=n, denominator=d, unresolved=unresolved, status=status,
                     percentage=100 * n / d if d and not unresolved else None)


def status_resolved(item):
    if item.accepted_alternative_id:
        return True
    if item.conflicting_status or item.citizen_reported_status == "unknown":
        return False
    if item.citizen_reported_status == "available":
        return True
    return all(a.citizen_reported_status != "unknown" and not a.conflicting_status
               for a in item.alternatives if a.applicability_status != Truth.FALSE)


def calculate_readiness(items, report, requirements):
    required = {r["requirement_id"] for r in requirements if r["mandatory"]}
    fields, known, potential = set(), set(), set()
    pending_waivers = {rid for e in report.exceptions if e.effect == "exempt" and e.evaluation.truth == Truth.UNKNOWN
                       for rid in e.affected_requirement_ids}
    for r in report.requirements:
        if r.requirement_id not in required or r.assessment_status == Status.NOT_APPLICABLE:
            continue
        if r.applicability_status == Truth.UNKNOWN or r.requirement_id in pending_waivers:
            potential.add(r.field_name)
        else:
            fields.add(r.field_name)
            if r.citizen_value is not None and r.original_status not in (
                Status.CLARIFICATION_REQUIRED, Status.INFORMATION_MISSING
            ) and not r.conflicting_fields:
                known.add(r.field_name)
    applicable = [i for i in items if i.applicable]
    unknown = [i for i in items if i.applicability_status == Truth.UNKNOWN and not i.exempt]
    counts = Counter(dict.fromkeys(("SATISFIED_DIRECTLY", "SATISFIED_BY_ALTERNATIVE", "PENDING",
                                    "MISSING", "EXPIRED", "UNKNOWN", "CLARIFICATION_REQUIRED", "HUMAN_REVIEW"), 0))
    counts.update(i.fulfilment_status for i in applicable if i.mandatory)
    fulfilled = counts["SATISFIED_DIRECTLY"] + counts["SATISFIED_BY_ALTERNATIVE"]
    covered = sum(i.explanation_parameters["evidence_complete"] for i in applicable)
    resolved = sum(status_resolved(i) for i in applicable)
    return DocumentReadinessSummary(
        information_completeness=indicator(len(known), len(fields), len(potential - fields)),
        document_readiness=indicator(fulfilled, sum(counts.values()), sum(i.mandatory for i in unknown)),
        evidence_coverage=indicator(covered, len(applicable), len(unknown)),
        document_status_completeness=indicator(resolved, len(applicable), len(unknown)),
        mandatory_counts=dict(counts), optional_count=sum(not i.mandatory for i in items),
        exempt_count=sum(i.exempt for i in items), review_count=sum(i.human_review_required for i in items))
