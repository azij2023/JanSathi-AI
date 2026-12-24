"""Unclear spoken drafts must not decide document status."""
from uuid import UUID

import pytest

from backend.api import routes
from backend.tests.test_safe_public import case, public_api, send


NEAR = "Mere paas haay pramaan patra nahi hai"
KEY = "income certificate"


def state(sid):
    return routes.workflow.memory.entries[UUID(sid)].state


@pytest.mark.parametrize("draft", [
    NEAR, NEAR.replace("haay", "haaee"), "मेरे पास हाई प्रमाण पत्र नहीं है",
    "मेरे पास हाय प्रमाण पत्र नहीं है।", "My high certificate is missing",
])
def test_confirm_specific_absence(public_api, draft):
    client, _ = public_api
    sid = case(client)
    old = state(sid).model_copy(deep=True)
    answer = send(client, draft, sid).json()["expected_answer"]
    assert answer["field"] == "public_certificate"
    assert answer["options"][0]["value"] == "confirm_missing_income"
    assert not state(sid).document_statuses
    report = f"/api/v1/sessions/{sid}/report?language=en"
    assert "income certificate · missing" not in client.get(report).json()["spoken_summary"].lower()
    resolved = send(client, "हाँ", sid, language="hi").json()
    assert resolved["expected_answer"]["field"] == "public_route"
    assert state(sid).document_statuses == {KEY:"missing"}
    assert state(sid).collected_facts == old.collected_facts
    assert state(sid).confirmed_facts == old.confirmed_facts
    summary = client.get(report).json()["spoken_summary"].lower()
    assert all(term in summary for term in ("income certificate", "missing", "school"))


@pytest.mark.parametrize("token", ["laay", "paraay", "उपाय", "graincome", "birth"])
def test_unrelated_name(public_api, token):
    client, _ = public_api
    sid = case(client)
    for text in [NEAR.replace("haay",token), "yes", "haan"]:
        reply = send(client, text, sid).json()
        assert reply["expected_answer"]["field"] == "public_certificate"
        assert state(sid).certificate_stage == "name"
        assert not state(sid).document_statuses
    send(client, "My admission receipt is missing", sid)
    assert state(sid).document_statuses == {"admission receipt":"missing"}


@pytest.mark.parametrize("draft", ["High certificate", "Mere paas haaee pramaan patra hai",
                                    "Maybe my high certificate is missing", "Is my high certificate missing?"])
def test_identity_not_availability(public_api, draft):
    client, _ = public_api
    sid = case(client)
    send(client, draft, sid)
    for text in ("yes", "yes"):
        response = send(client, text, sid).json()
        assert response["expected_answer"]["field"] == "public_document"
        assert not state(sid).document_statuses
    send(client, "available", sid)
    assert state(sid).document_statuses == {KEY:"available"}


@pytest.mark.parametrize("answer", ["cancel", "pata nahi", "रद्द करें", "not sure"])
def test_return_to_skipped_route(public_api, answer):
    client, _ = public_api
    sid = case(client)
    for text in ("skip", "I have my income certificate", NEAR, answer):
        send(client, text, sid)
    assert state(sid).pending_field == "public_institution"
    assert "public_route" in state(sid).deferred_fields
    assert state(sid).document_statuses == {KEY:"available"}


def test_contradiction(public_api):
    client, _ = public_api
    sid = case(client)
    for text in ("I have my income certificate", NEAR, "yes"):
        send(client, text, sid)
    assert state(sid).document_statuses[KEY] == "available"
    assert state(sid).document_conflicts[KEY] == "missing"
    assert state(sid).pending_field == "public_document"


def test_return_to_marks(public_api):
    client, _ = public_api
    sid = case(client)
    for text in ("Actually my marks were 56 percent", NEAR, "Haan"):
        result = send(client, text, sid).json()
    assert not result["public_scholarship"]
    assert state(sid).pending_field == "public_marks"
    assert state(sid).proposed_marks == 56 and state(sid).collected_facts["marks_percentage"] == 78
    assert state(sid).document_statuses == {KEY:"missing"}
