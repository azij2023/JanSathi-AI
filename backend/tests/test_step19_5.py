"""Synthetic Step 19.5 regressions. No remote generation, microphone or user data."""
import asyncio
from time import perf_counter

import numpy as np
import pytest

from backend import config
from backend.database.session_repository import SQLiteSessions
from backend.intelligence.deterministic_extraction import extract_deterministic_facts as extract
from backend.intelligence.normalization import normalize_indian_number as number, normalize_income_details
from backend.intelligence.spoken_numbers import HINDI, ROMAN
from backend.reports.service import get_case_report
from backend.retrieval.hybrid import retrieve_evidence
from backend.voice.audio_validation import measure
from backend.voice.quality import signal_status
from backend.voice.roman import roman_hindi
from backend.workflow import interactive
from backend.workflow.service import Workflow

HI = "मेरा बेटा ग्यारहवीं कक्षा में पढ़ता है। मेरे परिवार की सालाना आय डेढ़ लाख रुपये है। मेरे बेटे को दसवीं में अठहत्तर प्रतिशत अंक मिले हैं। मुझे उसकी पढ़ाई के लिए आर्थिक सहायता चाहिए।"
ROMAN_INPUT = "Mera beta gyarahvin kaksha mein padhta hai. Mere parivaar ki saalana aay dedh lakh rupaye hai. Mere bete ko dasvin mein athattar pratishat ank mile hain. Mujhe uski padhai ke liye aarthik sahayata chahiye."
EN = "My son is in Class 11 and scored 78% in Class 10. Our annual family income is ₹1,50,000. I need financial assistance for his education."
EDIT = "Correction: our annual family income is ₹4,20,000 instead of ₹1,50,000."


@pytest.fixture
def journey(monkeypatch):
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)
    monkeypatch.setattr(interactive, "retrieve_evidence", lambda *a, **kw:
                        retrieve_evidence(*a, methods=["lexical", "graph"], **kw))

    def chat(*messages):
        async def run():
            workflow = Workflow(development=True, interactive=True)
            turns = []
            for message in messages:
                turns.append(await workflow.run("demo", message, "en", turns[-1].session_id if turns else None))
            return turns
        return asyncio.run(run())
    return chat


def test_cardinal_coverage_and_source():
    for words in (HINDI, ROMAN):
        assert len(words) == 101
        for value, variants in enumerate(words):
            for word in variants.split("/"):
                mention = number(word + " प्रतिशत")
                assert mention.value == value and mention.unit == "percent", word
    result = extract(HI)
    assert result.percentages[0].mention.original_text == "अठहत्तर प्रतिशत"
    assert result.fields["marks_percentage"].expression == "मेरे बेटे को दसवीं में अठहत्तर प्रतिशत अंक मिले हैं"


@pytest.mark.parametrize("phrase,expected", [
    ("डेढ़ लाख", 150000), ("ढाई लाख", 250000), ("साढ़े तीन लाख", 350000),
    ("चार लाख बीस हजार", 420000), ("char lakh bees hazar", 420000),
    ("derh lakh", 150000), ("dedh laakh", 150000), ("dhai lakh", 250000),
    ("saadhe teen lakh", 350000), ("४.२ लाख", 420000), ("चार दशमलव दो लाख", 420000),
    ("seventy eight percent", 78), ("अट्ठहत्तर प्रतिशत", 78), ("athhattar percent", 78),
])
def test_spoken(phrase, expected):
    assert number(phrase).value == expected


def test_class_forms_and_unsupported_tokens():
    for word in "gyarahvin gyarahvi gyarvi gyaarhvi gyarahveen 11th".split() + ["class eleven"]:
        assert extract(word).fields["education_level"].value == "Class 11"
    for word in ["dasvin", "dasvi", "dasveen", "10th", "class ten"]:
        assert extract(word).fields["education_level"].value == "Class 10"
    for i, word in enumerate("पहली दूसरी तीसरी चौथी पाँचवीं छठी सातवीं आठवीं नौवीं दसवीं ग्यारहवीं बारहवीं".split(), 1):
        assert extract(word + " कक्षा").fields["education_level"].value == f"Class {i}"
    assert "education_level" not in extract("पहले मेरी आय डेढ़ लाख थी").fields
    for text in ("income deadluck", "income certificate ID 150000", "income in 2025", "income and 78 percent"):
        assert normalize_income_details(text) is None


@pytest.mark.parametrize("message", [HI, ROMAN_INPUT, EN])
def test_matching_interpretation(journey, message):
    first, = journey(message)
    assert first.current_intent == "education_financial_assistance"
    assert first.collected_facts == dict(beneficiary="son", education_level="Class 11", previous_exam_level="Class 10",
        marks_percentage=78, income_amount=150000, income_owner="family", income_period="annual", marks_context="previous")
    assert not first.confirmed_facts


@pytest.mark.parametrize("message", [
    EDIT, "I meant 420000, not 150000.", "Actually our family income is 4.2 lakh annually.",
    "Change the income from 150000 to 420000.",
    "Maine pehle galat bataya tha. Hamari saalana income dedh lakh nahi, char lakh bees hazar hai.",
])
def test_income_interrupts_enrollment(journey, message):
    _, _, before, edited, confirmed, reverse = journey(EN, "Yes", "Yes", message, "Yes", "150000 instead of 420000")
    assert before.pending_field == "student_status" and before.selected_service_id.endswith("-a")
    assert edited.pending_field == "income_amount" and not edited.selected_service_id
    assert "income_amount" not in edited.confirmed_facts
    assert edited.correction_history[-1] == ("income_amount", 150000, 420000, 4)
    assert edited.fact_provenance["income_amount"] == 4
    assert confirmed.selected_service_id.endswith("-b") and confirmed.pending_field == "student_status"
    assert confirmed.collected_facts["income_amount"] == 420000
    assert reverse.collected_facts["income_amount"] == 150000 and not reverse.selected_service_id


def test_ambiguous_or_personal(journey):
    for edit in ["Correction: income is 400000 or 500000", "Correction: income is deadluck"]:
        turn = journey(EN, "Yes", "Yes", edit)[-1]
        assert turn.pending_field == "income_amount" and not turn.selected_service_id
        assert "income_amount" not in turn.confirmed_facts and turn.clarification_required
    turn = journey(EN, "Yes", "Yes", "मेरी सालाना आय डेढ़ लाख नहीं, चार लाख बीस हजार रुपये है।")[-1]
    assert turn.collected_facts["income_owner"] == "personal"
    assert turn.collected_facts["income_amount"] == 420000 and not turn.selected_service_id


def test_other_interruptions(journey):
    start = (EN, "Yes", "Yes")
    turn = journey(*start, "Correction: He is in class 12 and scored 83% in class 11.")[-1]
    assert [turn.collected_facts[k] for k in ("education_level", "previous_exam_level", "marks_percentage")] == [
        "Class 12", "Class 11", 83]
    assert turn.pending_field == "marks_percentage"
    turn = journey(*start, "Correction: His previous exam was Class 9.")[-1]
    assert turn.collected_facts["previous_exam_level"] == "Class 9" and "marks_percentage" not in turn.confirmed_facts
    turn = journey(*start, "Correction: our income is monthly.")[-1]
    assert turn.collected_facts["income_period"] == "monthly" and "income_amount" not in turn.confirmed_facts
    turn = journey(*start, "Correction: my daughter", "Yes")[-1]
    assert turn.collected_facts == {"beneficiary": "daughter"} and not turn.selected_service_id
    has, lost, left = journey(*start, "enrolled", "I have my marksheet", "Actually I lost my marksheet",
                              "Correction: he is not enrolled.")[-3:]
    assert has.document_statuses["marksheet"] == "available" and lost.document_statuses["marksheet"] == "missing"
    assert left.collected_facts["student_status"] == "not_enrolled"


def test_saved_correction(tmp_path):
    async def run():
        path = tmp_path / "synthetic.db"
        workflow = Workflow(repository=SQLiteSessions(path))
        t = await workflow.run("owner", "Our annual family income is 150000.")
        t = await workflow.run("owner", EDIT, sid=t.session_id)
        await workflow.save_progress("owner", t.session_id, consent=True)
        restored = Workflow(repository=SQLiteSessions(path))
        await restored.resume("owner", t.session_id)
        report = await get_case_report(restored, "owner", t.session_id, "en")
        assert [r.value for r in report.citizen_information if r.field == "income_amount"] == [420000]
    asyncio.run(run())


def test_readable_rendering():
    assert roman_hindi(HI) == ROMAN_INPUT
    assert roman_hindi("Aisha ने ₹४,२०,००० और 78% marks।") == "Aisha ne ₹४,२०,००० aur 78% marks."
    assert roman_hindi("Only English.") is None


def test_capture_diagnostics():
    def signal(volume):
        return measure(np.full(1600, volume, dtype="float32"), "wav", 44100, 2, perf_counter())
    assert signal_status(signal(0), 0, "") == ("silent", ())
    assert signal_status(signal(.001), 0, "") == ("vad_rejected", ("low_volume",))
    assert signal_status(signal(.5), .1, "") == ("no_text", ())
    assert signal_status(signal(1), .1, "test") == ("transcribed", ("clipping",))
    assert signal(0).silence_ratio == signal(1).clipping_ratio == 1
