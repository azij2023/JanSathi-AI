"""Cross-reference, operator, mode and data-integrity knowledge tests."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.knowledge.loader import KnowledgePackValidationError, load_knowledge_pack
from backend.knowledge.schemas import KnowledgePack, RuleRecord
from backend.knowledge.validator import validate_knowledge_pack


@pytest.fixture
def raw_pack() -> dict:
    root = Path(__file__).resolve().parents[1] / "knowledge" / "demo"
    return {
        "manifest": json.loads((root / "manifest.json").read_text(encoding="utf-8")),
        **{
            name: json.loads((root / f"{name}.json").read_text(encoding="utf-8"))
            for name in ("services", "requirements", "documents", "rules", "exceptions", "actions", "sources")
        },
    }


def test_manifest_contains_required_validated_fields(raw_pack: dict) -> None:
    model = KnowledgePack.model_validate(raw_pack)
    assert model.manifest.pack_id
    assert model.manifest.created_date.isoformat() == "2026-01-01"
    assert validate_knowledge_pack(model) == []


def test_missing_mandatory_record_field_is_rejected(raw_pack: dict) -> None:
    del raw_pack["services"][0]["active_status"]
    with pytest.raises(ValidationError):
        KnowledgePack.model_validate(raw_pack)


def test_service_requires_english_and_hindi_labels(raw_pack: dict) -> None:
    del raw_pack["services"][0]["service_name"]["hi"]
    with pytest.raises(ValidationError):
        KnowledgePack.model_validate(raw_pack)


def test_duplicate_identifiers_are_rejected(raw_pack: dict) -> None:
    raw_pack["services"].append(dict(raw_pack["services"][0]))
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("Duplicate service identifiers" in error for error in errors)


def test_missing_source_reference_is_rejected(raw_pack: dict) -> None:
    raw_pack["requirements"][0]["source_ids"] = ["src-not-found"]
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("unknown identifier 'src-not-found'" in error for error in errors)


def test_broken_document_reference_is_rejected(raw_pack: dict) -> None:
    raw_pack["services"][0]["document_ids"].append("doc-not-found")
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("documents references unknown identifier 'doc-not-found'" in error for error in errors)


def test_unknown_service_reference_is_rejected(raw_pack: dict) -> None:
    raw_pack["requirements"][0]["service_id"] = "service-not-found"
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("unknown service 'service-not-found'" in error for error in errors)


def test_unsupported_rule_operator_is_rejected_by_schema(raw_pack: dict) -> None:
    raw_pack["rules"][0]["operator"] = "eval"
    with pytest.raises(ValidationError):
        KnowledgePack.model_validate(raw_pack)


def test_incompatible_rule_data_type_is_rejected(raw_pack: dict) -> None:
    raw_pack["rules"][0]["expected_value"] = "low"
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("between requires two numeric bounds" in error for error in errors)


def test_invalid_numeric_range_is_rejected(raw_pack: dict) -> None:
    raw_pack["rules"][0]["expected_value"] = [500000, 300000]
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("lower bound exceeds upper bound" in error for error in errors)


def test_non_finite_numeric_value_is_rejected(raw_pack: dict) -> None:
    raw_pack["rules"][0]["expected_value"] = [0, float("inf")]
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("between bounds must be numeric" in error for error in errors)


def test_invalid_in_operator_values_are_rejected(raw_pack: dict) -> None:
    raw_pack["rules"][0]["operator"] = "in"
    raw_pack["rules"][0]["expected_value"] = ["too low"]
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("incompatible with requirement data_type 'numeric'" in error for error in errors)


def test_duplicate_alternative_and_unknown_alternative_are_rejected(raw_pack: dict) -> None:
    raw_pack["documents"][0]["alternative_document_ids"] = ["no-doc", "no-doc"]
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("unknown identifier 'no-doc'" in error for error in errors)
    assert any("duplicate alternative" in error for error in errors)


def test_circular_alternative_dependencies_are_rejected(raw_pack: dict) -> None:
    admission = next(item for item in raw_pack["documents"] if item["document_id"] == "doc-admission")
    enrollment = next(item for item in raw_pack["documents"] if item["document_id"] == "doc-enrollment-letter")
    enrollment["alternative_document_ids"] = ["doc-admission"]
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("circular dependencies" in error for error in errors)


def test_service_cannot_link_requirement_assigned_to_another_service(raw_pack: dict) -> None:
    raw_pack["services"][0]["requirement_ids"] = ["req-b-education"]
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("requirement assigned to another service" in error for error in errors)


def test_demo_mode_rejects_non_demo_manifest(raw_pack: dict) -> None:
    raw_pack["manifest"]["fictional"] = False
    raw_pack["manifest"]["approval_status"] = "approved"
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("fictional=true" in error for error in errors)


def test_approved_mode_rejects_fictional_or_demo_only_sources(raw_pack: dict) -> None:
    pack = KnowledgePack.model_validate(raw_pack)
    errors = validate_knowledge_pack(pack, expected_mode="approved")
    assert any("Approved mode rejects fictional or non-approved manifests" in error for error in errors)
    assert any("Approved mode rejects fictional or unapproved source" in error for error in errors)


def test_approved_mode_rejects_explicit_fictional_text_even_if_flags_are_mislabelled(raw_pack: dict) -> None:
    raw_pack["manifest"].update(knowledge_mode="approved", fictional=False, approval_status="approved")
    for source in raw_pack["sources"]:
        source.update(fictional=False, approval_status="approved")
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack), expected_mode="approved")
    assert any("explicit demo/fictional marker" in error for error in errors)


def test_effective_date_before_creation_date_is_rejected(raw_pack: dict) -> None:
    raw_pack["manifest"]["effective_date"] = "2025-12-31"
    errors = validate_knowledge_pack(KnowledgePack.model_validate(raw_pack))
    assert any("effective_date cannot be earlier" in error for error in errors)


def test_condition_schema_supports_and_or_groups_and_rejects_mixed_shape(raw_pack: dict) -> None:
    conditional = next(item for item in raw_pack["documents"] if item["document_id"] == "doc-income")
    assert len(conditional["applicable_when"]["all"]) == 2
    rule_data = dict(raw_pack["rules"][0], operator="eq", expected_value=3)
    assert RuleRecord.model_validate(rule_data).expected_value == 3
    raw_pack["requirements"][0]["condition"] = {
        "all": [{"field": "x", "operator": "exists", "value": True}],
        "field": "y",
        "operator": "eq",
        "value": 1,
    }
    with pytest.raises(ValidationError):
        KnowledgePack.model_validate(raw_pack)


def test_condition_any_group_and_operator_shapes_are_validated() -> None:
    from backend.knowledge.schemas import ConditionExpression

    group = ConditionExpression.model_validate({
        "any": [
            {"field": "student_status", "operator": "eq", "value": "minor"},
            {"field": "student_status", "operator": "eq", "value": "applying"},
        ]
    })
    assert len(group.any) == 2
    with pytest.raises(ValidationError):
        ConditionExpression.model_validate({"field": "income", "operator": "between", "value": [1]})


def test_hindi_unicode_is_preserved_in_records_and_evidence(raw_pack: dict) -> None:
    pack = KnowledgePack.model_validate(raw_pack)
    assert pack.services[0].service_name.hi == "डेमो विद्यार्थी सहायता मार्ग A"
    hindi_source = next(item for item in pack.sources if item.language == "hi")
    assert "काल्पनिक प्रदर्शन" in hindi_source.original_text


def test_invalid_json_is_reported_without_echoing_source_content(tmp_path: Path) -> None:
    source_dir = Path(__file__).resolve().parents[1] / "knowledge" / "demo"
    for name in ("manifest.json", "services.json", "requirements.json", "documents.json", "rules.json", "exceptions.json", "actions.json", "sources.json"):
        (tmp_path / name).write_bytes((source_dir / name).read_bytes())
    (tmp_path / "services.json").write_text("{secret-like-source-content", encoding="utf-8")
    with pytest.raises(KnowledgePackValidationError) as captured:
        load_knowledge_pack("approved", tmp_path)
    assert "not readable UTF-8 JSON" in str(captured.value)
    assert "secret-like-source-content" not in str(captured.value)


@pytest.mark.parametrize("bounds", [[80, 50], [True, 90], [0, "100"], [0, float("inf")]])
def test_nested_condition_rejects_invalid_bounds(raw_pack: dict, bounds: list) -> None:
    raw_pack["documents"][0]["applicable_when"] = {
        "all": [{"any": [{"field": "previous_marks", "operator": "between", "value": bounds}]}]
    }
    with pytest.raises(ValidationError, match="applicable_when"):
        KnowledgePack.model_validate(raw_pack)


def test_approval_boundary_does_not_coerce_strings(raw_pack: dict) -> None:
    raw_pack["manifest"]["fictional"] = "true"
    with pytest.raises(ValidationError, match="fictional"):
        KnowledgePack.model_validate(raw_pack)
