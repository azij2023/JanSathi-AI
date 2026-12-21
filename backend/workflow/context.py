"""Interpret only narrowly scoped replies. Never persist a transcript."""
import re

from backend.intelligence.normalization import normalize_indian_number, find_numeric_mentions
from .state import Turn

YES = {"yes", "haan", "ha", "हाँ", "हां", "जी", "जी हाँ", "ji", "ji haan"}
NO = {"no", "nahi", "nahin", "नहीं", "जी नहीं", "ji nahi"}
SKIP = {"skip", "पता नहीं", "मुझे नहीं पता", "नहीं पता", "mujhe nahi pata", "pata nahi",
        "i do not know", "i don't know", "not sure", "maybe", "छोड़ें", "unsure"}
REPEAT = {"repeat", "repeat question", "please repeat", "फिर से", "दोहराएं", "dobara"}
INCOME = {"income_amount", "income_owner", "income_period", "income_approximate"}


def answer(t: Turn) -> bool:
    text = t.current_message.casefold().strip(" \n\t.!?।")
    key = t.pending_field
    if text in REPEAT and t.pending_question:
        t.operation = "repeat"
        t.assistant_response = t.pending_question
        t.response_type = "follow_up_question"
        return True
    if text in SKIP or (key.startswith("document:") and re.fullmatch(
        r"(?:i )?(?:cannot|can't) (?:get|provide|obtain)(?: it| this| that)?", text
    )):
        if key:
            t.deferred_fields.add(key)
            t.uncertain_facts.add(key)
            t.conflicting_facts.pop(key, None)
        t.operation = "defer"
    elif text in YES | NO:
        yes = text in YES
        if key in t.conflicting_facts:
            proposed = t.conflicting_facts[key]
            if not proposed:
                t.operation = "repeat"
                t.assistant_response = t.pending_question
                t.response_type = "clarification"
                t.clarification_required = True
                return True
            t.conflicting_facts.pop(key)
            if yes:
                if key == "beneficiary":
                    t.collected_facts.clear()
                    t.document_statuses.clear()
                    t.document_ids.clear()
                    t.document_conflicts.clear()
                    t.confirmed_facts.clear()
                    t.uncertain_facts.clear()
                    t.fact_provenance.clear()
                    t.correction_history.clear()
                    t.conflicting_facts.clear()
                    t.deferred_fields.clear()
                    t.evidence_references.clear()
                    t.retrieved_source_ids.clear()
                t.incoming = proposed
                t.correction = True
            t.operation = "resolve"
        elif key == "academic_record_state":
            t.incoming[key] = "ambiguous" if yes else "clear"
            t.operation = "record_state"
        elif key.startswith("document:"):
            t.documents[key[9:]] = "available" if yes else "missing"
            t.operation = "document"
        elif t.confirmation_fields:
            if t.confirmation_fields == ["conversion_confirmed"]:
                if yes:
                    t.incoming["conversion_confirmed"] = True
                else:
                    t.deferred_fields.add(key)
            elif key == "income_amount" and key in t.uncertain_facts and t.selected_service_id:
                if yes:
                    t.incoming = {"income_owner": "family", "income_period": "annual"}
                    t.correction = True
                else:
                    t.deferred_fields.add(key)
            if yes:
                t.confirmed_facts.update(t.confirmation_fields)
            else:
                t.uncertain_facts.update(t.confirmation_fields)
                t.confirmed_facts.difference_update(t.confirmation_fields)
            t.operation = "confirm" if yes else "deny"
        else:
            t.operation = "ambiguous"
    elif t.development and (update := re.fullmatch(
        r"(?:actually|correction)[, ]+(?:i am |student is )?(enrolled|applying|minor)", text
    )):
        t.incoming["student_status"] = update[1]
        t.operation = "status"
        t.correction = True
    elif text in {"enrolled", "applying", "minor", "नामांकित", "enrolled hai", "i am enrolled"}:
        t.incoming["student_status"] = {"नामांकित": "enrolled", "enrolled hai": "enrolled",
                                        "i am enrolled": "enrolled"}.get(text, text)
        t.operation = "status"
    else:
        if len(text) > 50:
            return False
        number = normalize_indian_number(text)
        if not number or not (
            re.fullmatch(r"₹?\s*\d[\d,.]*(?:\s*(?:%|lakh|lac|लाख|rupees|रुपये|thousand|हजार|k))?", text)
            or any(m.original_text == text for m in find_numeric_mentions(text))
        ):
            return False
        if len(t.confirmation_fields) > 1:
            t.pending_field = ""
            t.operation = "ambiguous"
            return True
        if key == "income_amount" and number.unit != "percent":
            t.incoming = {key: number.value}
            if t.collected_facts.get("income_approximate"):
                t.incoming["income_approximate"] = False
                t.correction = True
            if t.selected_service_id and not t.confirmation_fields and key not in t.conflicting_facts:
                t.incoming.update(income_owner="family", income_period="annual")
        elif key == "marks_percentage" and number.unit != "rupees" and 0 <= number.value <= 100:
            t.incoming[key] = number.value
        elif key == "education_level" and number.unit == "number" and number.value in range(1, 13):
            t.incoming[key] = f"Class {number.value}"
        elif number.unit == "percent":
            return False
        else:
            t.operation = "ambiguous"
            return True
        t.operation = "number"
        t.correction = t.correction or key in t.conflicting_facts
    t.pending_field = t.pending_question = ""
    t.confirmation_fields = []
    return True


def merge(t: Turn):
    old, new = t.collected_facts, t.incoming
    if "beneficiary" in new and old and old.get("beneficiary") != new["beneficiary"]:
        t.conflicting_facts["beneficiary"] = {"beneficiary": new["beneficiary"]}
        return
    for key, value in list(new.items()):
        if key in new and key in old and old[key] != value and not t.correction:
            group = INCOME if key in INCOME else {key}
            target = "income_amount" if key in INCOME else key
            t.conflicting_facts[target] = {k: new.pop(k) for k in list(new) if k in group}
    for key, value in new.items():
        if old.get(key) != value:
            if key in old:
                t.correction_history = [*t.correction_history[-15:], (key, old[key], value, t.turn_id)]
            t.changed.add(key)
            t.confirmed_facts.discard(key)
        old[key] = value
        t.fact_provenance[key] = t.turn_id
        t.deferred_fields.discard(key)
        t.uncertain_facts.discard(key)
        t.conflicting_facts.pop(key, None)
    if "income_amount" in old and new.keys() & INCOME:
        if t.correction and "income_amount" in t.changed and "income_approximate" not in new:
            old.pop("income_approximate", None)
            t.fact_provenance.pop("income_approximate", None)
            t.confirmed_facts.discard("income_approximate")
        if t.changed & INCOME:
            old.pop("conversion_confirmed", None)
            t.confirmed_facts.discard("conversion_confirmed")
            t.fact_provenance.pop("conversion_confirmed", None)
        if old.get("income_owner") != "family" or old.get("income_period") != "annual":
            t.uncertain_facts.add("income_amount")
        else:
            t.uncertain_facts.discard("income_amount")
    if new.get("conversion_confirmed"):
        t.uncertain_facts.discard("income_amount")
    for doc, status in ({} if t.development else t.documents).items():
        if status != "unknown" or doc not in t.document_statuses:
            t.document_statuses[doc] = status
            t.changed.add("document_statuses")
    if t.operation == "resolve":
        t.confirmed_facts.update(new)
