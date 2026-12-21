"""Offline tests for knowledge-mode isolation and indexed lookups."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend import config
from backend.knowledge.loader import (
    KnowledgePackValidationError,
    KnowledgeUnavailableError,
    clear_knowledge_cache,
    get_knowledge_base,
    get_knowledge_status,
    load_knowledge_pack,
)
from backend.knowledge.schemas import KnowledgePack
from backend.knowledge.validator import validate_knowledge_pack


@pytest.fixture(autouse=True)
def reset_knowledge_cache() -> None:
    clear_knowledge_cache()
    yield
    clear_knowledge_cache()


def test_successful_demo_pack_loading_is_explicitly_fictional() -> None:
    base = load_knowledge_pack("demo")
    assert base.get_knowledge_status() == {
        "status": "ready",
        "knowledge_mode": "demo",
        "pack_id": "jansathi-demo-education-v1",
        "version": "1.0.0",
        "fictional": True,
        "approval_status": "demo_only",
        "service_count": 2,
    }
    assert base.pack.manifest.fictional is True
    assert base.pack.manifest.approval_status == "demo_only"


def test_service_lookup_and_unknown_service_are_explicit() -> None:
    base = load_knowledge_pack("demo")
    service = base.get_service("demo-student-support-a")
    assert service is not None
    assert service.service_name.en == "Demo Student Support Pathway A"
    assert base.get_service("not-present") is None


def test_requirement_document_rule_exception_action_and_source_lookups() -> None:
    base = load_knowledge_pack("demo")
    service_id = "demo-student-support-a"
    assert {item.requirement_id for item in base.get_requirements(service_id)} == {
        "req-a-education", "req-a-income", "req-a-marks", "req-a-status"
    }
    assert {item.document_id for item in base.get_documents(service_id)} >= {"doc-income", "doc-admission"}
    assert {item.rule_id for item in base.get_rules(service_id)} == {"rule-a-income-band", "rule-a-marks-floor"}
    assert base.get_exceptions(service_id)[0].exception_id == "exception-minor-bank-proof"
    assert base.get_actions(service_id)[0].action_type == "collect_information"
    assert base.get_source("src-documents").page_number == 3
    assert len(base.get_service_sources(service_id)) >= 5
    assert base.get_source("missing-source") is None


def test_lookup_results_are_cached_without_reloading_pack() -> None:
    first = get_knowledge_base()
    second = get_knowledge_base()
    assert first is second


def test_demo_mode_rejects_an_external_pack_path() -> None:
    with pytest.raises(KnowledgeUnavailableError, match="bundled synthetic"):
        load_knowledge_pack("demo", Path("somewhere-else"))


def test_unsupported_mode_fails_safely() -> None:
    with pytest.raises(KnowledgeUnavailableError, match="KNOWLEDGE_MODE"):
        load_knowledge_pack("automatic")


def test_approved_mode_without_pack_fails_closed_and_never_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "approved")
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)
    assert get_knowledge_status()["status"] == "unavailable"
    assert get_knowledge_status()["fictional"] is False
    with pytest.raises(KnowledgeUnavailableError, match="requires KNOWLEDGE_PACK_PATH"):
        load_knowledge_pack()


def test_approved_mode_rejects_missing_configured_directory(tmp_path: Path) -> None:
    with pytest.raises(KnowledgeUnavailableError, match="directory is unavailable"):
        load_knowledge_pack("approved", tmp_path / "does-not-exist")


def test_fictional_demo_pack_is_rejected_when_approved_mode_is_requested() -> None:
    demo_pack = load_knowledge_pack("demo").pack
    errors = validate_knowledge_pack(demo_pack, expected_mode="approved")
    assert any("does not match configured mode" in error for error in errors)
    assert any("Approved mode rejects fictional" in error for error in errors)


def test_empty_knowledge_pack_is_rejected_by_schema() -> None:
    source = load_knowledge_pack("demo").pack.model_dump(mode="json")
    source["services"] = []
    with pytest.raises(Exception):
        KnowledgePack.model_validate(source)
