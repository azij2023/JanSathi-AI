"""Cross-record and mode-specific validation for knowledge packs."""

from __future__ import annotations

from datetime import date
from math import isfinite
from typing import Any

from backend.knowledge.schemas import KnowledgeMode, KnowledgePack, RequirementRecord

SUPPORTED_OPERATORS = {"eq", "ne", "lt", "lte", "gt", "gte", "in", "between", "exists"}
_NUMERIC_OPERATORS = {"lt", "lte", "gt", "gte", "between"}


def _check_value_type(value: Any, data_type: str) -> bool:
    if data_type == "numeric":
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and (not isinstance(value, float) or isfinite(value))
        )
    if data_type == "boolean":
        return isinstance(value, bool)
    if data_type in {"categorical", "string", "date"}:
        if not isinstance(value, str):
            return False
        if data_type == "date":
            try:
                return date.fromisoformat(value).isoformat() == value
            except ValueError:
                return False
        return True
    return value is None or isinstance(value, (str, int, float, bool))


def validate_knowledge_pack(
    pack: KnowledgePack,
    expected_mode: KnowledgeMode | None = None,
) -> list[str]:
    """Return actionable validation errors without echoing source content."""

    errors: list[str] = []
    manifest = pack.manifest
    mode = expected_mode or manifest.knowledge_mode
    if manifest.knowledge_mode != mode:
        errors.append(f"Manifest mode {manifest.knowledge_mode!r} does not match configured mode {mode!r}.")
    if manifest.effective_date is not None and manifest.effective_date < manifest.created_date:
        errors.append("Manifest effective_date cannot be earlier than created_date.")

    collections = {
        "service": pack.services,
        "requirement": pack.requirements,
        "document": pack.documents,
        "rule": pack.rules,
        "exception": pack.exceptions,
        "action": pack.actions,
        "source": pack.sources,
    }
    id_fields = {
        "service": "service_id",
        "requirement": "requirement_id",
        "document": "document_id",
        "rule": "rule_id",
        "exception": "exception_id",
        "action": "action_id",
        "source": "source_id",
    }
    ids: dict[str, set[str]] = {}
    for kind, records in collections.items():
        field = id_fields[kind]
        values = [getattr(record, field) for record in records]
        if len(values) != len(set(values)):
            errors.append(f"Duplicate {kind} identifiers are not allowed.")
        ids[kind] = set(values)

    service_by_id = {item.service_id: item for item in pack.services}
    requirement_by_id = {item.requirement_id: item for item in pack.requirements}
    document_by_id = {item.document_id: item for item in pack.documents}

    def refs(label: str, values: list[str], known: set[str]) -> None:
        for value in values:
            if value not in known:
                errors.append(f"{label} references unknown identifier {value!r}.")

    manifest_doc_ids = set(manifest.source_documents)
    if len(manifest_doc_ids) != len(manifest.source_documents):
        errors.append("Manifest source_documents contains duplicate identifiers.")
    for source in pack.sources:
        if source.document_id not in manifest_doc_ids:
            errors.append(f"Source {source.source_id!r} uses a document_id absent from manifest.source_documents.")
    for source_doc_id in manifest.source_documents:
        if source_doc_id not in {item.document_id for item in pack.sources}:
            errors.append(f"Manifest references source document {source_doc_id!r} with no source record.")

    for service in pack.services:
        refs(f"Service {service.service_id} requirements", service.requirement_ids, ids["requirement"])
        refs(f"Service {service.service_id} documents", service.document_ids, ids["document"])
        refs(f"Service {service.service_id} exceptions", service.exception_ids, ids["exception"])
        refs(f"Service {service.service_id} actions", service.action_ids, ids["action"])
        refs(f"Service {service.service_id} sources", service.source_ids, ids["source"])
        for requirement_id in service.requirement_ids:
            requirement = next((item for item in pack.requirements if item.requirement_id == requirement_id), None)
            if requirement is not None and requirement.service_id != service.service_id:
                errors.append(f"Service {service.service_id!r} includes a requirement assigned to another service.")
        for exception_id in service.exception_ids:
            exception = next((item for item in pack.exceptions if item.exception_id == exception_id), None)
            if exception is not None and exception.service_id != service.service_id:
                errors.append(f"Service {service.service_id!r} includes an exception assigned to another service.")
        for action_id in service.action_ids:
            action = next((item for item in pack.actions if item.action_id == action_id), None)
            if action is not None and action.service_id != service.service_id:
                errors.append(f"Service {service.service_id!r} includes an action assigned to another service.")

    for requirement in pack.requirements:
        if requirement.service_id not in service_by_id:
            errors.append(f"Requirement {requirement.requirement_id!r} references unknown service {requirement.service_id!r}.")
        refs(f"Requirement {requirement.requirement_id} sources", requirement.source_ids, ids["source"])

    for document in pack.documents:
        refs(
            f"Document {document.document_id} requirements",
            document.associated_requirement_ids,
            ids["requirement"],
        )
        refs(f"Document {document.document_id} alternatives", document.alternative_document_ids, ids["document"])
        refs(f"Document {document.document_id} sources", document.source_ids, ids["source"])
        if len(document.alternative_document_ids) != len(set(document.alternative_document_ids)):
            errors.append(f"Document {document.document_id!r} contains duplicate alternative document identifiers.")

    for rule in pack.rules:
        if rule.service_id not in service_by_id:
            errors.append(f"Rule {rule.rule_id!r} references unknown service {rule.service_id!r}.")
        requirement = requirement_by_id.get(rule.requirement_id)
        if requirement is None:
            errors.append(f"Rule {rule.rule_id!r} references unknown requirement {rule.requirement_id!r}.")
        elif requirement.service_id != rule.service_id:
            errors.append(f"Rule {rule.rule_id!r} and its requirement belong to different services.")
        elif rule.field != requirement.field_name:
            errors.append(f"Rule {rule.rule_id!r} field does not match its requirement field_name.")
        if rule.operator not in SUPPORTED_OPERATORS:
            errors.append(f"Rule {rule.rule_id!r} uses unsupported operator {rule.operator!r}.")
        elif requirement is not None:
            _validate_rule_value(rule, requirement, errors)
        refs(f"Rule {rule.rule_id} sources", rule.source_ids, ids["source"])

    for exception in pack.exceptions:
        if exception.service_id not in service_by_id:
            errors.append(f"Exception {exception.exception_id!r} references unknown service {exception.service_id!r}.")
        refs(
            f"Exception {exception.exception_id} requirements",
            exception.affected_requirement_ids,
            ids["requirement"],
        )
        refs(f"Exception {exception.exception_id} documents", exception.affected_document_ids, ids["document"])
        refs(
            f"Exception {exception.exception_id} alternatives",
            exception.alternative_document_ids,
            ids["document"],
        )
        refs(f"Exception {exception.exception_id} sources", exception.source_ids, ids["source"])
        alternatives = exception.alternative_requirement_ids or []
        refs(f"Exception {exception.exception_id} alternative requirements", alternatives, ids["requirement"])
        if any(key in requirement_by_id and requirement_by_id[key].service_id != exception.service_id
               for key in alternatives):
            errors.append("Alternative requirement belongs to a different service.")
        if exception.effect == "alternative_requirement" and not alternatives:
            errors.append("Alternative requirement effect needs a target.")
        if exception.effect == "alternative_document" and not exception.alternative_document_ids:
            errors.append("Alternative document effect needs a target.")
        if exception.effect == "exempt" and (not exception.affected_requirement_ids or alternatives
                                              or exception.alternative_document_ids):
            errors.append("Exemption needs explicit affected requirements and no ambiguous alternatives.")
        for requirement_id in exception.affected_requirement_ids:
            requirement = requirement_by_id.get(requirement_id)
            if requirement is not None and requirement.service_id != exception.service_id:
                errors.append(f"Exception {exception.exception_id!r} affects a requirement assigned to another service.")
        service = service_by_id.get(exception.service_id)
        if service is not None:
            for document_id in exception.affected_document_ids:
                if document_id in ids["document"] and document_id not in service.document_ids:
                    errors.append(f"Exception {exception.exception_id!r} affects a document not linked to its service.")
            for document_id in exception.alternative_document_ids:
                if document_id in ids["document"] and document_id not in service.document_ids:
                    errors.append(f"Exception {exception.exception_id!r} uses an alternative not linked to its service.")

    for action in pack.actions:
        if action.service_id not in service_by_id:
            errors.append(f"Action {action.action_id!r} references unknown service {action.service_id!r}.")
        refs(f"Action {action.action_id} sources", action.source_ids, ids["source"])

    _validate_alternative_cycles(pack, errors)

    if mode == "demo":
        if manifest.fictional is not True or manifest.approval_status != "demo_only":
            errors.append("Demo mode requires fictional=true and approval_status='demo_only'.")
        for source in pack.sources:
            if source.fictional is not True or source.approval_status != "demo_only":
                errors.append(f"Demo source {source.source_id!r} must be fictional and demo_only.")
    elif mode == "approved":
        if manifest.fictional or manifest.approval_status != "approved":
            errors.append("Approved mode rejects fictional or non-approved manifests.")
        for source in pack.sources:
            if source.fictional or source.approval_status != "approved":
                errors.append(f"Approved mode rejects fictional or unapproved source {source.source_id!r}.")
            if _has_explicit_demo_marker(source.original_text):
                errors.append(f"Approved mode rejects source {source.source_id!r} with an explicit demo/fictional marker.")

    return errors


def _validate_rule_value(rule: Any, requirement: RequirementRecord, errors: list[str]) -> None:
    value = rule.expected_value
    data_type = requirement.data_type
    if rule.operator == "exists":
        if value is not None and type(value) is not bool:
            errors.append(f"Rule {rule.rule_id!r} exists operator accepts only a boolean or null expected_value.")
        return
    if rule.operator == "between":
        if data_type == "date":
            if (not isinstance(value, list) or len(value) != 2 or
                    not all(_check_value_type(x, "date") for x in value) or value[0] > value[1]):
                errors.append(f"Rule {rule.rule_id!r} requires ordered ISO date bounds.")
            return
        if data_type != "numeric" or not isinstance(value, list) or len(value) != 2:
            errors.append(f"Rule {rule.rule_id!r} between requires two numeric bounds.")
            return
        if any(not _check_value_type(item, "numeric") for item in value):
            errors.append(f"Rule {rule.rule_id!r} between bounds must be numeric.")
        elif value[0] > value[1]:
            errors.append(f"Rule {rule.rule_id!r} has an invalid numeric range: lower bound exceeds upper bound.")
        return
    if rule.operator == "in":
        if not isinstance(value, list) or not value:
            errors.append(f"Rule {rule.rule_id!r} in operator requires a non-empty list.")
        elif any(not _check_value_type(item, data_type) for item in value):
            errors.append(f"Rule {rule.rule_id!r} has values incompatible with requirement data_type {data_type!r}.")
        return
    if rule.operator in _NUMERIC_OPERATORS and data_type not in {"numeric", "date"}:
        errors.append(f"Rule {rule.rule_id!r} operator {rule.operator!r} requires a numeric requirement.")
    elif not _check_value_type(value, data_type):
        errors.append(f"Rule {rule.rule_id!r} expected_value is incompatible with requirement data_type {data_type!r}.")


def _has_explicit_demo_marker(text: str) -> bool:
    normalized = text.casefold()
    markers = ("fictional", "demo-only", "demo only", "काल्पनिक", "डेमो-केवल", "डेमो केवल")
    return any(marker in normalized for marker in markers)


def _validate_alternative_cycles(pack: KnowledgePack, errors: list[str]) -> None:
    graph = {document.document_id: document.alternative_document_ids for document in pack.documents}
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(document_id: str) -> bool:
        if document_id in visiting:
            return True
        if document_id in visited:
            return False
        visiting.add(document_id)
        has_cycle = any(visit(target) for target in graph.get(document_id, []))
        visiting.remove(document_id)
        visited.add(document_id)
        return has_cycle

    if any(visit(document_id) for document_id in graph if document_id not in visited):
        errors.append("Alternative document relationships must not contain circular dependencies.")
