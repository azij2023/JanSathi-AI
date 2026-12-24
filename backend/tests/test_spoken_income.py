"""Question scope and disclosure on the public site."""
from uuid import UUID

import pytest

from backend.api import routes
from backend.tests.test_safe_public import public_api, send

INCOME = "Mere parivaar ki saalana aae dedh lakh rupaye hain"
GRADE = "Mera beta gyarahvin kaksha mein padhta hai"


def state(sid):
    return routes.workflow.memory.entries[UUID(sid)].state


def test_separate_answers(public_api):
    client, _ = public_api
    sid = send(client, GRADE).json()["session_id"]
    for text in [INCOME, "Mere bete ko dasvin mein athattar pratishat ank mile hain",
                 "Mujhe uski padhai ke liye aarthik sahayata chahiye"]:
        assert send(client, text, sid).json()["expected_answer"]["field"] == "spoken_income"
        assert "income_amount" not in state(sid).collected_facts
    assert state(sid).support_requested
    assert state(sid).collected_facts["marks_percentage"] == 78
    send(client, "Mere paas haaee pramaan patra nahi hai", sid)
    assert not state(sid).document_statuses
    assert send(client, "yes", sid).json()["expected_answer"]["field"] == "spoken_income"
    assert not state(sid).confirmed_facts
    assert state(sid).document_statuses["income certificate"] == "missing"
    send(client, "haan", sid)
    t = state(sid)
    assert t.confirmed_facts == {"income_amount", "income_period", "income_owner"}
    assert t.fact_provenance["income_amount"] == t.turn_id
    assert not t.public_discovery and not t.income_draft


@pytest.mark.parametrize("answer", ["no", "not sure", "cancel", "पता नहीं"])
def test_preserve_confirmed(public_api, answer):
    client, _ = public_api
    sid = send(client, INCOME).json()["session_id"]
    send(client, "yes", sid)
    old = state(sid).model_copy(deep=True)
    send(client, INCOME.replace("dedh lakh", "235000"), sid)
    report = client.get(f"/api/v1/sessions/{sid}/report?language=en").json()
    assert "235000" not in str(report).replace(",", "")
    send(client, answer, sid)
    t = state(sid)
    assert not t.income_draft
    assert t.collected_facts == old.collected_facts
    assert t.confirmed_facts == old.confirmed_facts
    assert t.fact_provenance == old.fact_provenance


@pytest.mark.parametrize("amount", ["USD 3500", "do lakh ya teen lakh", "shayad 150000",
                                    "fees 10000", "loan 42000", "savings 35000", "marks 78"])
def test_not_a_proposal(public_api, amount):
    client, _ = public_api
    sid = send(client, INCOME.replace("dedh lakh", amount)).json()["session_id"]
    assert not state(sid).income_draft
    assert "income_amount" not in state(sid).collected_facts


def test_edit_then_grade(public_api):
    client, _ = public_api
    sid = send(client, GRADE).json()["session_id"]
    send(client, INCOME, sid)
    send(client, "edit income", sid)
    send(client, "175000", sid)
    assert send(client, "yes", sid).json()["expected_answer"]["field"] == "education_level"
    assert "education_level" not in state(sid).confirmed_facts
    assert state(sid).collected_facts["income_amount"] == 175000


@pytest.mark.parametrize("reply", ["yes?", "haan?", "do lakh rupaye", "150000 CAD"])
def test_edit_needs_separate_confirmation(public_api, reply):
    client, _ = public_api
    sid = send(client, INCOME).json()["session_id"]
    send(client, reply, sid)
    draft = state(sid).income_draft
    assert "income_amount" not in state(sid).collected_facts
    if reply == "do lakh rupaye":
        assert draft.amount == 200000
    if "CAD" in reply:
        assert not draft or draft.amount is None
