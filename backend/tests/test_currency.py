"""Synthetic monetary regressions. No live provider or shared database."""
import asyncio
from time import perf_counter

import pytest

from backend.database.session_repository import SQLiteSessions
from backend.intelligence.normalization import (
    contextual_income_change, interpret_income, normalize_income_details, normalize_indian_number,
)
from backend.voice.scoring import entities, compare, normalized
from backend.workflow.service import Workflow

PREFIX = "Our annual family income is "


@pytest.mark.parametrize("form", [
    "₹150000", "₹ 1,50,000", "₹1,50,000.00", "Rs150000", "Rs 150000", "Rs.150000",
    "Rs. 150000", "Rs.1,50,000", "Rs. 1,50,000", "RS.1,50,000", "rs 1,50,000",
    "Rs 1,50,000/-", "INR150000", "INR 150000", "INR 1,50,000", "INR 150,000",
    "150000 rupees", "150000 INR", "1,50,000 rupees", "150,000 rupees", "1,50,000/-",
    "1.5 lakh", "1.50 lakh", "1.5 lakhs", "1.5 lac", "1.5 lacs", "1 lakh 50 thousand",
    "One lakh fifty thousand", "One hundred and fifty thousand", "Dedh lakh", "Derh lakh",
    "Dedh laakh", "डेढ़ लाख", "डेढ़ लाख रुपये", "१,५०,००० रुपये", "₹ 1,50,000 INR",
])
def test_formats(form):
    result = normalize_income_details(PREFIX+form+".")
    assert (result.amount,result.period,result.owner) == (150000,"annual","family")
    assert result.expression == form


@pytest.mark.parametrize("form", [
    "$1.50,000 rupees", "1,2,000 rupees", "12.3.4", "1,50,00", "₹1,500,00", "Rs.1,50,000.000",
    "₹-500", "-₹150000", "₹ 1 50 000", "78%", "Class 11", "2025-26", "01/03/2025",
    "phone 9876543210", "ID 123456", "unknown", "not ₹500", "tade lakh", "tedalaag prupayaa", "1 lock 50,000 rupees",
])
def test_no_fragment(form):
    assert "income_amount" not in entities(PREFIX+form)


@pytest.mark.parametrize("form", ["USD 150000", "$150000", "£150000", "150000 euros", "€150000"])
def test_unsupported(form):
    result = interpret_income(PREFIX+form)
    assert result.status == "unsupported" and result.candidate.amount == 150000
    assert normalize_income_details(PREFIX+form) is None
    assert normalize_indian_number(form) is None


@pytest.mark.parametrize("form", ["$1,50,000 rupees", "₹150000 dollars", "Rs 150000 USD"])
def test_conflicting_markers(form):
    case = dict(reference=PREFIX+"150000 rupees",expected={"income_amount":150000})
    result = compare(case,PREFIX+form+".")
    assert result["candidate"] == 150000 and result["currency"] == "conflict"
    assert result["income_status"] == "ambiguous" and "income_amount" in result["mismatches"]
    assert result["errors"]["normalized_wer"][0] > 0


def test_evaluation_and_zero():
    assert normalized("Rs.1,50,000.") == normalized("₹150,000.00") == normalized("150000 rupees")
    assert entities(PREFIX+"zero")["income_amount"] == 0
    assert entities("I have no income.") == {"income_amount":0,"income_owner":"personal"}
    assert "income_amount" not in entities("I do not know my father's income.")
    assert "income_amount" not in entities("My income certificate is missing.")


def test_ownership_and_scope():
    assert normalize_income_details("My father's weekly income is Rs.3500").owner == "parent"
    assert normalize_income_details("Guardian income ₹500 per day").owner == "guardian"
    assert normalize_income_details("Guardian income ₹500 per day").period == "daily"
    assert normalize_income_details("Family income is ₹500 weekly").period == "weekly"
    assert normalize_income_details("The scholarship amount is ₹50,000 and my family income is ₹2,00,000.").amount == 200000
    assert normalize_income_details("Our monthly family income is ₹25,000 and the school fees are ₹15,000 annually.").period == "monthly"
    assert normalize_income_details("Our income is either ₹150000 or ₹250000") is None


def test_direction():
    assert contextual_income_change("I meant ₹4.2 lakh, not ₹1.5 lakh.",150000).amount == 420000
    assert contextual_income_change("I meant ₹4.2 lakh, not ₹1.5 lakh.",250000) is None
    assert normalize_income_details("Maine galat bataya tha. Family income dedh lakh nahi, char lakh bees hazaar hai.").amount == 420000
    assert normalize_income_details("Change our annual income from 1,50,000 to 4,20,000.").amount == 420000


def test_bound():
    start = perf_counter()
    for s in ["1"*100000, "1,"*50000, "0"*1800+" rupees", "9."*900]:
        assert normalize_income_details(PREFIX+s) is None
        assert normalize_indian_number(s) is None
    assert perf_counter()-start < 2


def test_resume_unconfirmed_currency(tmp_path):
    async def run():
        path = tmp_path/"fixture.db"
        workflow = Workflow(repository=SQLiteSessions(path))
        turn = await workflow.run("test", PREFIX+"$1,50,000 rupees.")
        assert "income_amount" not in turn.collected_facts
        assert "Indian rupees" in turn.pending_question and not turn.selected_service_id
        await workflow.save_progress("test", turn.session_id, consent=True)
        restored = Workflow(repository=SQLiteSessions(path))
        info = await restored.resume("test", turn.session_id)
        answer = await restored.run("test","Yes",sid=turn.session_id,revision=info.revision)
        assert answer.collected_facts["income_amount"] == 150000
        assert answer.fact_provenance["income_amount"] == 2
        assert "income_amount" in answer.confirmed_facts
    asyncio.run(run())


@pytest.mark.parametrize("lang,word", [("hi","भारतीय"),("hinglish","Indian"),("en","Indian")])
def test_demo_currency_disambiguation(lang,word):
    async def run():
        workflow = Workflow(development=True,interactive=True)
        turn = await workflow.run("demo", PREFIX+"$1,50,000 rupees.",lang)
        assert word in turn.pending_question and turn.document_checklist is None
        denied = await workflow.run("demo","no",lang,turn.session_id)
        assert "income_amount" not in denied.collected_facts
        corrected = await workflow.run("demo","Rs.1,50,000",lang,turn.session_id)
        assert corrected.collected_facts["income_amount"] == 150000
    asyncio.run(run())
