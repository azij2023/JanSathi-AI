"""Field-level merging that retains evidence and surfaces unresolved conflicts."""

from __future__ import annotations

from dataclasses import dataclass

from backend.intelligence.deterministic_extraction import DeterministicExtraction, FieldEvidence
from backend.intelligence.schemas import Intent


@dataclass(frozen=True)
class MergedFacts:
    fields: dict[str, FieldEvidence]
    conflicts: dict[str, tuple[FieldEvidence, ...]]
    clarification_required: bool


def merge_facts(
    deterministic: DeterministicExtraction,
    semantic_intent: Intent | None = None,
) -> MergedFacts:
    """Prefer clear explicit facts; preserve conflicts instead of picking a guess."""

    fields = dict(deterministic.fields)
    conflicts = dict(deterministic.conflicts)
    deterministic_intent = fields.get("intent")

    if semantic_intent is not None:
        llm_intent = FieldEvidence(semantic_intent, "llm", None, False)
        if deterministic_intent is None or deterministic_intent.value == "unknown":
            fields["intent"] = llm_intent
        elif deterministic.intent_decision.decisive:
            # Explicit correction, approval, document, service, and fact rules win.
            pass
        elif deterministic_intent.value == semantic_intent:
            fields["intent"] = llm_intent
        else:
            conflicts["intent"] = (deterministic_intent, llm_intent)
            fields["intent"] = FieldEvidence("clarification", "deterministic", "conflicting intent evidence", True)

    clarification_required = bool(conflicts)
    if clarification_required:
        fields["clarification_required"] = FieldEvidence(True, "deterministic", "unresolved field conflict")
        if deterministic.intent_decision.intent not in {"official_approval_request", "correct_information"}:
            fields["intent"] = FieldEvidence("clarification", "deterministic", "unresolved field conflict", True)
    return MergedFacts(fields, conflicts, clarification_required)


def values_from_merged(merged: MergedFacts) -> dict[str, object]:
    """Return values for internal schema construction, excluding conflicted fields."""

    values = {name: evidence.value for name, evidence in merged.fields.items()}
    for name in merged.conflicts:
        if name != "intent":
            values.pop(name, None)
    return values
