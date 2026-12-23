"""Interpret only narrowly scoped replies. Never persist a transcript."""
import re

from backend.intelligence.normalization import normalize_indian_number, find_numeric_mentions
from backend.intelligence.spoken_numbers import SCALAR
from .state import Turn

YES = {"yes, correct", "yes correct", "that’s right", "that's right", "bilkul", "haan sahi hai", "yes", "correct", "सही है", "sahi hai", "haan", "ha", "हाँ", "हां", "जी", "जी हाँ", "ji", "ji haan", "haan ji", "हाँ जी", "हां जी", "जी हां"}
NO = {"no", "nahi", "nahin", "नहीं", "जी नहीं", "ji nahi", "nahi ji", "nahin ji", "नहीं जी"}
SKIP = {"skip", "पता नहीं", "मुझे नहीं पता", "नहीं पता", "mujhe nahi pata", "pata nahi",
        "i do not know", "i don't know", "not sure", "maybe", "छोड़ें", "unsure"}
REPEAT = {"repeat", "repeat question", "please repeat", "फिर से", "दोहराएं", "dobara"}
INCOME = {"income_amount", "income_owner", "income_period", "income_approximate"}


def answer(t: Turn) -> bool:
    text = t.current_message.casefold().strip(" \n\t.!?।")
    key = t.pending_field
    if key and text in {"galat hai", "badalna hai", "गलत है", "no, change it"} and t.confirmation_fields:
        text = "no"
    if key and text in {"shayad","शायद","i am not sure","i'm not sure"}:
        text = "not sure"
    if key == "income_amount" and "currency_candidate" in t.conflicting_facts.get(key, {}):
        if text in {"yes, indian rupees", "yes indian rupees", "haan rupaye mein", "inr", "yes inr", "yes, inr", "rupees", "indian rupees", "हाँ रुपये", "haan rupaye"}:
            text = "yes"
        if text in NO:
            t.conflicting_facts[key] = {}
            t.operation = "deny"
            return True
    if t.interactive and key.startswith("document:"):
        from .recovery import RECEIPT, APPLIED, NEGATIVE
        if text in RECEIPT:
            text = "yes"
        elif text in NEGATIVE:
            text = "no"
        elif text in APPLIED:
            text = "pending"
        if text in SKIP | {"i am not sure whether i have it", "not sure if i have it", "i'm not sure if i have it"}:
            t.documents[key[9:]] = "unknown"
            t.deferred_fields.add(key)
            t.operation = "document"
            t.pending_field = t.pending_question = ""
            return True
        if text in {"mere paas hai", "hai", "मेरे पास है", "है", "i have it", "available"}:
            text = "yes"
        elif text in {"abhi nahi hai", "nahi hai", "नहीं है", "अभी नहीं है", "missing", "i don't have it"}:
            text = "no"
        elif text in {"expired", "pending", "expire ho gaya", "लंबित", "समाप्त"}:
            t.documents[key[9:]] = "pending" if text in {"pending", "लंबित"} else "expired"
            t.operation = "document"
            t.pending_field = t.pending_question = ""
            return True
    if t.interactive and key == "support" and text in {"school fees", "fees", "school ki fees", "स्कूल की फीस", "फीस"}:
        t.operation = "support"
        t.pending_field = t.pending_question = ""
        return True
    if (t.interactive or not t.development) and key == "income_period" and not t.confirmation_fields:
        if text in {"annual", "annually", "yearly", "per year", "सालाना", "वार्षिक", "saalana", "salana"}:
            t.incoming["income_period"] = "annual"
        elif text in {"monthly", "per month", "मासिक", "har mahine"}:
            t.incoming["income_period"] = "monthly"
        elif text in {"weekly", "daily"}:
            t.incoming["income_period"] = text
        if t.incoming:
            t.operation = "period"
            t.pending_field = t.pending_question = ""
            return True
    if t.interactive and key == "income_owner" and text in YES | NO:
        if text in YES:
            t.incoming["income_owner"] = "family"
            t.correction = True
        else:
            t.deferred_fields.add("income_amount")
        t.operation = "owner"
        t.pending_field = t.pending_question = ""
        return True
    if text in REPEAT and t.pending_question:
        t.operation = "repeat"
        t.assistant_response = t.pending_question
        t.response_type = "follow_up_question"
        return True
    if key == "percentage_meaning" and t.pending_percentage is not None and text not in SKIP:
        previous = {"previous exam", "पिछली परीक्षा", "pichhli exam"}
        if text in previous | {"actual", "actual marks", "actual result", "actual exam result", "marks",
                               "प्राप्त अंक", "असली अंक", "result"}:
            t.incoming = {"marks_percentage": t.pending_percentage,
                          "marks_context": "previous" if text in previous else "achieved"}
            t.operation = "meaning"
        elif text in {"target", "goal", "लक्ष्य", "मेरा लक्ष्य", "target hai"}:
            t.operation = "target"
        elif text in YES | NO:
            t.operation = "repeat"
            t.assistant_response = t.pending_question
            t.clarification_required = True
            t.response_type = "clarification"
            return True
        else:
            return False
    elif text in SKIP or (key.startswith("document:") and re.fullmatch(
        r"(?:i )?(?:cannot|can't) (?:get|provide|obtain)(?: it| this| that)?", text
    )):
        if key:
            t.deferred_fields.add(key)
            t.uncertain_facts.add(key)
            t.conflicting_facts.pop(key, None)
        t.operation = "defer"
    elif text in YES | NO:
        yes = text in YES
        if key == "exam_context" and "marks_percentage" in t.collected_facts:
            if yes:
                t.incoming["marks_context"] = "previous"
                t.confirmed_facts.add("marks_percentage")
                t.correction = True
                t.operation = "confirm"
            else:
                t.uncertain_facts.add("marks_percentage")
                t.confirmed_facts.discard("marks_percentage")
                t.operation = "deny"
        elif key in t.conflicting_facts:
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
                    t.support_requested = False
                    t.collected_facts.clear()
                    t.document_statuses.clear()
                    t.document_ids.clear()
                    t.document_conflicts.clear()
                    t.confirmed_facts.clear()
                    t.uncertain_facts.clear()
                    t.fact_provenance.clear()
                    t.correction_history.clear()
                    t.corrected_fields.clear()
                    t.conflicting_facts.clear()
                    t.deferred_fields.clear()
                    t.evidence_references.clear()
                    t.retrieved_source_ids.clear()
                if key == "income_amount" and "currency_candidate" in proposed:
                    proposed[key] = proposed.pop("currency_candidate")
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
            elif key == "income_amount" and key in t.uncertain_facts and t.selected_service_id and not t.interactive:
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
            (key in {"marks_percentage", "education_level", "income_amount"} and SCALAR.fullmatch(text))
            or re.fullmatch(r"₹?\s*\d[\d,.]*(?:\s*(?:%|lakh|lac|लाख|rupees|रुपये|thousand|हजार|k))?", text)
            or any(m.original_text == text for m in find_numeric_mentions(text))
        ):
            return False
        if key == "income_amount" and number.unit != "percent" and number.value < 1_000_000_000:
            t.incoming = {key: number.value}
            if t.collected_facts.get("income_approximate"):
                t.incoming["income_approximate"] = False
                t.correction = True
            if (t.selected_service_id or t.interactive) and not t.confirmation_fields and key not in t.conflicting_facts:
                t.incoming.update(income_owner="family", income_period="annual")
        elif key == "marks_percentage" and number.unit != "rupees" and 0 <= number.value <= 100:
            t.incoming[key] = number.value
            t.incoming["marks_context"] = "previous" if t.selected_service_id else "achieved"
        elif key == "education_level" and number.unit == "number" and number.value in range(1, 13):
            t.incoming[key] = f"Class {number.value}"
        elif number.unit == "percent":
            return False
        else:
            t.operation = "ambiguous"
            return True
        t.operation = "number"
        t.correction = (t.correction or key in t.conflicting_facts or (t.interactive and key in t.uncertain_facts)
                        or (not t.development and not t.confirmation_fields and not t.selected_service_id
                            and key in t.collected_facts))
    t.pending_percentage = None
    t.pending_field = t.pending_question = ""
    t.confirmation_fields = []
    return True


def merge(t: Turn):
    old, new = t.collected_facts, t.incoming
    if (new.get("beneficiary") == "child" and old.get("beneficiary") in {"son","daughter"}
            and not t.correction and "beneficiary" not in t.conflicting_facts):
        new.pop("beneficiary")
    if ("beneficiary" in new and old and old.get("beneficiary") != new["beneficiary"]
            and ("beneficiary" in old or set(old) - INCOME)):
        t.conflicting_facts["beneficiary"] = {"beneficiary": new["beneficiary"]}
        return
    if (new.get("income_owner") == "other" and old.get("income_owner") in {"personal", "family"}
            and t.operation != "resolve"):
        t.conflicting_facts["income_amount"] = {k:new.pop(k) for k in list(new) if k in INCOME}
    if "student_status" in new and "admission_context" in old:
        old.pop("admission_context")
        t.fact_provenance.pop("admission_context", None)
        t.changed.add("admission_context")
    if (t.interactive or not t.development) and t.correction:
        # Replace mutually exclusive current study descriptions. Keep previous exam history.
        superseded = set()
        if "education_level" in new and not ({"education_stage", "course"} & new.keys()):
            superseded = {"education_stage", "academic_year", "semester", "course"}
        elif "education_stage" in new and "education_level" not in new:
            superseded = {"education_level"}
        for key in superseded & old.keys():
            t.changed.add(key)
            old.pop(key)
            t.fact_provenance.pop(key, None)
            t.confirmed_facts.discard(key)
            t.uncertain_facts.discard(key)
            t.conflicting_facts.pop(key, None)
    if (t.correction and len(t.percentages) == 1 and t.percentages[0].kind in
            {"target", "expected", "predicted", "attendance", "scholarship", "fee_concession", "threshold"}
            and old.get("marks_percentage") == t.percentages[0].mention.value):
        # A correction of meaning retracts the earlier score. No replacement score was supplied.
        for key in ("marks_percentage", "marks_context", "previous_exam_level"):
            if key in old:
                t.changed.add(key)
                old.pop(key)
                t.fact_provenance.pop(key, None)
                t.confirmed_facts.discard(key)
                t.uncertain_facts.discard(key)
                t.conflicting_facts.pop(key, None)
    if "marks_percentage" in new:
        if "marks_percentage" in old and new["marks_percentage"] != old["marks_percentage"] and not t.correction:
            t.conflicting_facts["marks_percentage"] = {
                k: new.pop(k) for k in ("marks_percentage", "marks_context", "previous_exam_level") if k in new}
        elif old.get("marks_context") == "previous" and "previous_exam_level" not in new and (
                t.correction or old.get("marks_percentage") == new["marks_percentage"]):
            if new.get("marks_context") in {"achieved", "reported"}:
                new["marks_context"] = "previous"
    for key, value in list(new.items()):
        if key == "marks_context":
            continue
        if key in new and key in old and old[key] != value and not t.correction:
            group = INCOME if key in INCOME else {key}
            target = "income_amount" if key in INCOME else key
            t.conflicting_facts[target] = {k: new.pop(k) for k in list(new) if k in group}
    for key, value in new.items():
        if old.get(key) != value:
            if key in old:
                t.corrected_fields.add(key)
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
        if t.changed & {"income_owner", "income_period"}:
            t.confirmed_facts.discard("income_amount")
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
    if t.operation == "resolve" and t.correction:
        t.confirmed_facts.update(new.keys() - {"marks_context", "income_approximate", "beneficiary"})
    if t.changed & {"previous_exam_level", "education_level"} and "marks_percentage" in old:
        if "previous_exam_level" in t.changed:
            t.confirmed_facts.discard("marks_percentage")
        exam = old.get("previous_exam_level")
        if (exam and old.get("education_level") and old.get("marks_context") == "previous"
                and old["education_level"] != f"Class {int(exam.split()[-1]) + 1}"):
            old["marks_context"] = "reported"
            t.confirmed_facts.discard("marks_percentage")
    if old.get("marks_context") == "unattributed":
        t.uncertain_facts.add("marks_percentage")
