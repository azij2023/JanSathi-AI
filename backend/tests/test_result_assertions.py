"""Only an asserted exam result or an ownership answer may change the score."""
from uuid import UUID

import pytest

from backend.api import routes
from backend.tests.test_safe_public import case, public_api, send


@pytest.mark.parametrize("text", [
    "If my son scored 44 percent would he qualify",
    "If my son scored 44 percent would he qualify?",
    "He might have scored 53 percent",
    "He needs 91 percent to qualify",
    "My son paid 80% of the fee",
    "अगर मेरे बेटे को 55 प्रतिशत अंक मिले तो क्या होगा",
    "Mere bete ko 88 percent marks chahiye",
    "His attendance is 79%",
    "I think my son scored 52%",
    "I refuse to confirm my son scored 42%",
    "Mujhe lagta hai mere bete ke 54 percent marks the",
    "मुझे लगता है मेरे बेटे के 55 प्रतिशत अंक थे",
])
def test_not_a_result(public_api, text):
    client, _ = public_api
    sid = case(client)
    entry = routes.workflow.memory.entries[UUID(sid)]
    old = entry.state.model_copy(deep=True)
    reply = send(client, text, sid).json()
    assert reply["public_scholarship"]["conditions"][0]["value"] == 78
    assert not entry.state.marks_stage
    for name in ("collected_facts", "confirmed_facts", "correction_history", "fact_provenance",
                 "document_statuses", "pending_field"):
        assert getattr(old, name) == getattr(entry.state, name)


@pytest.mark.parametrize("answer", ["Those are my son's marks", "Those are my son’s marks", "my son"])
def test_interrupted_revision(public_api, answer):
    client, _ = public_api
    sid = case(client)
    entry = routes.workflow.memory.entries[UUID(sid)]
    old = entry.state.model_copy(deep=True)
    for message in ["Actually my marks were 51%", "My son needs assistance",
                    "Do not cancel", "His attendance is 90%", "My son has no income certificate"]:
        result = send(client, message, sid, language="en").json()
        assert result["expected_answer"]["field"] == "public_marks"
        assert not result["public_scholarship"]
        assert entry.state.proposed_marks == 51
        assert entry.state.correction_history == old.correction_history
        assert entry.state.collected_facts == old.collected_facts
        assert entry.state.fact_provenance == old.fact_provenance
    assert "missing" in result["response"]
    assert entry.state.document_statuses["income certificate"] == "missing"
    assert send(client, answer, sid).json()["public_scholarship"]["conditions"][0]["value"] == 51
    assert entry.state.proposed_marks is None
    assert len(entry.state.correction_history) == len(old.correction_history) + 1


@pytest.mark.parametrize("negative,cancel", [
    ("don't cancel", "cancel please"),
    ("रद्द मत करें", "कृपया बदलाव रद्द करें"),
    ("cancel mat karo", "please cancel karo"),
])
def test_cancel_word_scope(public_api, negative, cancel):
    client, _ = public_api
    sid = case(client)
    entry = routes.workflow.memory.entries[UUID(sid)]
    old = entry.state.model_copy(deep=True)
    send(client, "Actually my marks were 65%", sid)
    send(client, negative, sid)
    assert entry.state.proposed_marks == 65
    data = send(client, cancel, sid).json()
    assert data["expected_answer"]["field"] == "public_route"
    assert entry.state.proposed_marks is None
    assert entry.state.correction_history == old.correction_history
    assert entry.state.collected_facts == old.collected_facts


def test_unclear_first_document_does_not_mask_second(public_api):
    client, _ = public_api
    sid = case(client)
    send(client, "Actually my marks were 56%", sid)
    reply = send(client, "Income certificate and my admission receipt is missing", sid, language="en").json()
    state = routes.workflow.memory.entries[UUID(sid)].state
    assert state.document_statuses["admission receipt"] == "missing"
    assert "missing" in reply["response"] and not reply["public_scholarship"]
    assert state.collected_facts["marks_percentage"] == 78 and state.proposed_marks == 56
