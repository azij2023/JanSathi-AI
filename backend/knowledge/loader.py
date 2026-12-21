"""Load and index knowledge packs once per process.

The knowledge package is intentionally not imported by the citizen chat route.
Callers must explicitly obtain a repository before reading any pack content.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from backend import config
from backend.knowledge.schemas import (
    ActionRecord,
    DocumentRecord,
    ExceptionRecord,
    KnowledgeMode,
    KnowledgePack,
    KnowledgeManifest,
    RequirementRecord,
    RuleRecord,
    ServiceRecord,
    SourceRecord,
)
from backend.knowledge.validator import validate_knowledge_pack

T = TypeVar("T", bound=BaseModel)


class KnowledgeUnavailableError(RuntimeError):
    """Safe error raised when the explicitly selected pack cannot be loaded."""


class KnowledgePackValidationError(ValueError):
    """Actionable validation failure without echoing source text or file data."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("Knowledge pack validation failed: " + " ".join(errors))


def _validate_model(model_type: type[T], value: Any, label: str) -> T:
    try:
        return model_type.model_validate(value)
    except ValidationError as error:
        safe_errors = []
        for item in error.errors(include_url=False, include_input=False):
            location = ".".join(str(part) for part in item.get("loc", ())) or "root"
            safe_errors.append(f"{label}.{location}: {item.get('msg', 'invalid value')}")
        raise KnowledgePackValidationError(safe_errors) from None


def _read_json(root: Path, name: str) -> Any:
    path = root / name
    if not path.is_file():
        raise KnowledgeUnavailableError(f"Knowledge pack is missing required file {name}.")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        # Never include file contents or OS paths in diagnostics.
        raise KnowledgePackValidationError([f"{name} is not readable UTF-8 JSON."]) from None


def _records(root: Path, name: str, model_type: type[T]) -> list[T]:
    value = _read_json(root, name)
    if not isinstance(value, list):
        raise KnowledgePackValidationError([f"{name} must contain a JSON array."])
    output = []
    for index, record in enumerate(value):
        output.append(_validate_model(model_type, record, f"{name}[{index}]"))
    return output


class KnowledgeBase:
    """Validated immutable-by-convention pack and dictionary-based indexes."""

    def __init__(self, pack: KnowledgePack) -> None:
        self.pack = pack
        self._services = {record.service_id: record for record in pack.services}
        self._requirements = {record.requirement_id: record for record in pack.requirements}
        self._documents = {record.document_id: record for record in pack.documents}
        self._rules = {record.rule_id: record for record in pack.rules}
        self._exceptions = {record.exception_id: record for record in pack.exceptions}
        self._actions = {record.action_id: record for record in pack.actions}
        self._sources = {record.source_id: record for record in pack.sources}

    def get_service(self, service_id: str) -> ServiceRecord | None:
        return self._services.get(service_id)

    def get_requirements(self, service_id: str | None = None) -> tuple[RequirementRecord, ...]:
        if service_id is None:
            return tuple(self.pack.requirements)
        service = self.get_service(service_id)
        return tuple(self._requirements[item] for item in service.requirement_ids if item in self._requirements) if service else ()

    def get_documents(self, service_id: str | None = None) -> tuple[DocumentRecord, ...]:
        if service_id is None:
            return tuple(self.pack.documents)
        service = self.get_service(service_id)
        return tuple(self._documents[item] for item in service.document_ids if item in self._documents) if service else ()

    def get_rules(self, service_id: str | None = None) -> tuple[RuleRecord, ...]:
        records = self.pack.rules if service_id is None else tuple(
            item for item in self.pack.rules if item.service_id == service_id
        )
        return tuple(records)

    def get_exceptions(self, service_id: str | None = None) -> tuple[ExceptionRecord, ...]:
        if service_id is None:
            return tuple(self.pack.exceptions)
        service = self.get_service(service_id)
        return tuple(self._exceptions[item] for item in service.exception_ids if item in self._exceptions) if service else ()

    def get_actions(self, service_id: str | None = None) -> tuple[ActionRecord, ...]:
        if service_id is None:
            return tuple(self.pack.actions)
        service = self.get_service(service_id)
        return tuple(self._actions[item] for item in service.action_ids if item in self._actions) if service else ()

    def get_source(self, source_id: str) -> SourceRecord | None:
        return self._sources.get(source_id)

    def get_service_sources(self, service_id: str) -> tuple[SourceRecord, ...]:
        service = self.get_service(service_id)
        if service is None:
            return ()
        source_ids = list(service.source_ids)
        for records in (
            self.get_requirements(service_id),
            self.get_documents(service_id),
            self.get_rules(service_id),
            self.get_exceptions(service_id),
            self.get_actions(service_id),
        ):
            for record in records:
                for source_id in record.source_ids:
                    if source_id not in source_ids:
                        source_ids.append(source_id)
        return tuple(self._sources[item] for item in source_ids if item in self._sources)

    def get_knowledge_status(self) -> dict[str, Any]:
        manifest = self.pack.manifest
        return {
            "status": "ready",
            "knowledge_mode": manifest.knowledge_mode,
            "pack_id": manifest.pack_id,
            "version": manifest.version,
            "fictional": manifest.fictional,
            "approval_status": manifest.approval_status,
            "service_count": len(self.pack.services),
        }


def load_knowledge_pack(
    mode: KnowledgeMode | str | None = None,
    pack_path: str | Path | None = None,
) -> KnowledgeBase:
    """Load a complete validated pack from the selected mode's isolated root."""

    selected_mode = config.KNOWLEDGE_MODE if mode is None else str(mode).casefold()
    if selected_mode not in {"demo", "approved"}:
        raise KnowledgeUnavailableError("KNOWLEDGE_MODE must be either 'demo' or 'approved'.")

    if selected_mode == "demo":
        if pack_path is not None:
            raise KnowledgeUnavailableError("Demo mode loads only the bundled synthetic demonstration pack.")
        root = Path(__file__).resolve().parent / "demo"
    else:
        configured_path = pack_path if pack_path is not None else config.KNOWLEDGE_PACK_PATH
        if not configured_path:
            raise KnowledgeUnavailableError("Approved mode requires KNOWLEDGE_PACK_PATH to name a validated pack directory.")
        root = Path(configured_path).expanduser()
        if not root.is_dir():
            raise KnowledgeUnavailableError("The configured approved knowledge pack directory is unavailable.")

    manifest = _validate_model(KnowledgeManifest, _read_json(root, "manifest.json"), "manifest.json")
    pack = _validate_model(
        KnowledgePack,
        {
            "manifest": manifest,
            "services": _records(root, "services.json", ServiceRecord),
            "requirements": _records(root, "requirements.json", RequirementRecord),
            "documents": _records(root, "documents.json", DocumentRecord),
            "rules": _records(root, "rules.json", RuleRecord),
            "exceptions": _records(root, "exceptions.json", ExceptionRecord),
            "actions": _records(root, "actions.json", ActionRecord),
            "sources": _records(root, "sources.json", SourceRecord),
        },
        "knowledge_pack",
    )
    errors = validate_knowledge_pack(pack, expected_mode=selected_mode)  # type: ignore[arg-type]
    if errors:
        raise KnowledgePackValidationError(errors)
    return KnowledgeBase(pack)


@lru_cache(maxsize=4)
def get_knowledge_base() -> KnowledgeBase:
    """Return a cached process-wide repository; no lookup rereads JSON files."""

    return load_knowledge_pack(config.KNOWLEDGE_MODE, config.KNOWLEDGE_PACK_PATH)


def clear_knowledge_cache() -> None:
    """Clear the process cache, primarily for tests and explicit reconfiguration."""

    get_knowledge_base.cache_clear()


def get_knowledge_status() -> dict[str, Any]:
    try:
        return get_knowledge_base().get_knowledge_status()
    except (KnowledgeUnavailableError, KnowledgePackValidationError):
        return {
            "status": "unavailable",
            "knowledge_mode": config.KNOWLEDGE_MODE,
            "fictional": False,
            "approval_status": "unavailable",
            "message": "No validated knowledge pack is available for the configured mode.",
        }


def get_service(service_id: str) -> ServiceRecord | None:
    return get_knowledge_base().get_service(service_id)


def get_requirements(service_id: str | None = None) -> tuple[RequirementRecord, ...]:
    return get_knowledge_base().get_requirements(service_id)


def get_documents(service_id: str | None = None) -> tuple[DocumentRecord, ...]:
    return get_knowledge_base().get_documents(service_id)


def get_rules(service_id: str | None = None) -> tuple[RuleRecord, ...]:
    return get_knowledge_base().get_rules(service_id)


def get_exceptions(service_id: str | None = None) -> tuple[ExceptionRecord, ...]:
    return get_knowledge_base().get_exceptions(service_id)


def get_actions(service_id: str | None = None) -> tuple[ActionRecord, ...]:
    return get_knowledge_base().get_actions(service_id)


def get_source(source_id: str) -> SourceRecord | None:
    return get_knowledge_base().get_source(source_id)


def get_service_sources(service_id: str) -> tuple[SourceRecord, ...]:
    return get_knowledge_base().get_service_sources(service_id)
