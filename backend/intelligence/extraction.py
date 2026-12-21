"""Compatibility helpers backed by the modular deterministic pipeline."""

from __future__ import annotations

from backend.intelligence.deterministic_extraction import extract_deterministic_facts
from backend.intelligence.intent_rules import is_official_approval_request
from backend.intelligence.response_templates import authority_boundary_response
from backend.intelligence.schemas import StructuredReply


def normalize_explicit_facts(message: str, result: StructuredReply) -> StructuredReply:
    """Apply deterministic facts without replacing semantic fields absent from input."""

    extracted = extract_deterministic_facts(message)
    updates = {
        name: evidence.value
        for name, evidence in extracted.fields.items()
        if name not in {"intent", "detected_language"}
    }
    if extracted.intent_decision.intent == "correct_information":
        updates["intent"] = "correct_information"
    return result.model_copy(update=updates)


__all__ = [
    "authority_boundary_response",
    "is_official_approval_request",
    "normalize_explicit_facts",
]
