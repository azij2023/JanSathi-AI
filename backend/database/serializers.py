"""Allowlist continuation fields. Never serialize a Turn or an entire Session."""
import json
from decimal import Decimal, InvalidOperation
from uuid import UUID

from backend.documents.schemas import DocumentObservation
from backend.workflow.state import Session
from .schemas import Context, Facts, InvalidProgress, Saved, SessionInfo, WORKFLOW_VERSION


def encode(value):
    if isinstance(value, Decimal):
        return {"decimal": str(value)}
    return value


def decode(value):
    if isinstance(value, dict) and set(value) == {"decimal"} and isinstance(value["decimal"], str):
        return Decimal(value["decimal"])
    return value


class Proposal(Facts):
    currency_candidate: int | float | None = None


def validated(values, schema=Facts):
    result = schema.model_validate(values).model_dump(exclude_none=True)
    if set(result) != set(values):
        raise ValueError("Null facts must be omitted")
    return result


def context(state):
    return Context(
        support_requested=state.support_requested,
        service_scope="public" if state.knowledge_mode == "public" else "competition",
        public_route=state.public_route, public_institution=state.public_institution,
        marks_stage=state.marks_stage, proposed_marks=state.proposed_marks,
        public_switch=state.public_switch, public_review=state.public_review,
        review=state.review,
        income_draft=state.income_draft,
        certificate_stage=state.certificate_stage,
        public_version=state.public_version, public_document=state.public_document,
        public_exception=state.public_exception,
        public_inquiry=state.public_inquiry, public_ends=state.public_ends,
        public_validity=state.public_validity,
        public_discovery=state.public_discovery,
        public_domicile=state.public_domicile,
        public_year=state.public_year,
        public_board=state.public_board,
        support_confirmed="support_requested" in state.confirmed_facts,
        corrected_fields=sorted(state.corrected_fields & state.collected_facts.keys()),
        question_attempts=state.question_attempts,
        turn_id=state.turn_id, current_intent=state.current_intent, previous_intent=state.previous_intent,
        pending_percentage=state.pending_percentage,
        confirmation_fields=state.confirmation_fields, uncertain_facts=sorted(state.uncertain_facts),
        deferred_fields=sorted(state.deferred_fields),
        conflicting_facts={key: {k: encode(v) for k, v in validated(group, Proposal).items()}
                           for key, group in state.conflicting_facts.items()},
    ).model_dump_json()


def columns(state):
    return (state.preferred_language, state.selected_service_id, state.current_stage, state.previous_stage,
            state.workflow_status, state.pending_field, state.knowledge_pack_id, state.knowledge_pack_version,
            state.knowledge_mode, WORKFLOW_VERSION, context(state))


def write_children(db, state, timestamp):
    sid = str(state.session_id)
    db.execute("DELETE FROM citizen_facts WHERE session_id=?", (sid,))
    facts = validated(state.collected_facts)
    db.executemany("INSERT INTO citizen_facts VALUES (?,?,?,?,?)", [
        (sid, name, json.dumps(encode(value), ensure_ascii=False, allow_nan=False),
         name in state.confirmed_facts, state.fact_provenance.get(name)) for name, value in facts.items()])
    old = {row["document_id"]: row for row in db.execute(
        "SELECT * FROM document_observations WHERE session_id=?", (sid,))}
    db.execute("DELETE FROM document_observations WHERE session_id=?", (sid,))
    for name, status in state.document_statuses.items():
        key = state.document_ids.get(name, name)
        conflict = state.document_conflicts.get(name)
        DocumentObservation(document_id=key, citizen_reported_status=status, conflicting_status=conflict)
        previous = old.get(key)
        updated = previous["updated_at"] if previous and (previous["status"], previous["conflicting_status"]) == (
            status, conflict) else timestamp
        db.execute("INSERT INTO document_observations VALUES (?,?,?,?,?,?,?)",
                   (sid, key, name, status, conflict, status != "unknown" and not conflict, updated))
    db.execute("DELETE FROM requirement_assessments WHERE session_id=?", (sid,))
    db.execute("DELETE FROM readiness_snapshots WHERE session_id=?", (sid,))
    for req in state.requirement_assessments:
        db.execute("INSERT INTO requirement_assessments VALUES (?,?,?,?,?,?,?,?)", (
            sid, req.requirement_id, req.applicability_status, req.assessment_status, json.dumps(req.rule_ids),
            json.dumps(req.exception_ids), json.dumps(req.supporting_source_ids), timestamp))
    if state.document_checklist:
        summary = state.document_checklist.readiness
        for name in ("information_completeness", "document_readiness", "evidence_coverage",
                     "document_status_completeness"):
            metric = getattr(summary, name)
            db.execute("INSERT INTO readiness_snapshots VALUES (?,?,?,?,?,?,?)",
                       (sid, name, metric.numerator, metric.denominator, metric.unresolved, metric.status, timestamp))


def info(row):
    try:
        return SessionInfo.model_validate(dict(row))
    except ValueError:
        raise InvalidProgress from None


def restore_workflow_state(db, row):
    if row["workflow_schema_version"] != WORKFLOW_VERSION or row["consent"] != 1:
        raise InvalidProgress
    sid = row["session_id"]
    try:
        metadata = info(row)
        if metadata.expires_at <= metadata.updated_at:
            raise InvalidProgress
        ctx = Context.model_validate_json(row["context_json"])
        values, provenance, confirmed = {}, {}, set()
        for r in db.execute("SELECT * FROM citizen_facts WHERE session_id=?", (sid,)):
            name = r["field"]
            values[name] = decode(json.loads(r["value_json"]))
            if r["confirmed"]:
                confirmed.add(name)
            if r["source_turn"] is not None:
                provenance[name] = r["source_turn"]
        documents, conflicts, ids = {}, {}, {}
        for r in db.execute("SELECT * FROM document_observations WHERE session_id=?", (sid,)):
            doc = DocumentObservation(document_id=r["document_id"], citizen_reported_status=r["status"],
                                      conflicting_status=r["conflicting_status"])
            name = r["name"]
            documents[name] = doc.citizen_reported_status
            ids[name] = doc.document_id
            if doc.conflicting_status:
                conflicts[name] = doc.conflicting_status
        proposed = {key: validated({k: decode(v) for k, v in group.items()}, Proposal)
                    for key, group in ctx.conflicting_facts.items()}
        state = Session(session_id=UUID(sid), preferred_language=metadata.preferred_language,
            selected_service_id=row["selected_service_id"], current_stage=row["current_stage"],
            previous_stage=row["previous_stage"], workflow_status=row["workflow_status"],
            pending_field=row["pending_field"], knowledge_pack_id=row["knowledge_pack_id"],
            knowledge_pack_version=row["knowledge_version"], knowledge_mode=row["knowledge_mode"],
            collected_facts=validated(values), fact_provenance=provenance, confirmed_facts=confirmed,
            document_statuses=documents, document_ids=ids, document_conflicts=conflicts,
            conflicting_facts=proposed, **ctx.model_dump(exclude={"conflicting_facts","support_confirmed","service_scope"}))
        if ctx.support_requested and ctx.support_confirmed:
            state.confirmed_facts.add("support_requested")
        return Saved(metadata, state)
    except (ValueError, TypeError, InvalidOperation, RecursionError):
        raise InvalidProgress from None
