import pytest

from backend.tests.test_safe_public import public_api, case, send


@pytest.mark.parametrize("text,expected", [
    ("My income certificate expires next month", "future"),
    ("I am not applying for renewal, this is fresh", "fresh"),
    ("I have my admission receipt but my income certificate is missing", "both"),
    ("Is there a scholarship for my sister?", "switch"),
    ("I am certain my income certificate is missing", "missing"),
])
def test_context(public_api, text, expected):
    client, _ = public_api
    sid = case(client)
    answer = send(client, text, sid).json()
    card = answer["public_scholarship"]
    report = client.get(f"/api/v1/sessions/{sid}/report?language=hinglish").json()
    assert report["public_scholarship"] == card
    if expected == "switch":
        assert not card
    elif expected == "fresh":
        assert card["route"] == expected
    else:
        receipt, income = card["items"][1:3]
        if expected == "future":
            assert income.get("validity") == "future"
        else:
            assert income["citizen_reported_status"] == "missing"
            if expected == "both":
                assert receipt["citizen_reported_status"] == "available"


@pytest.mark.parametrize("expression,expected", [
    ("expires 2026-12-23", "expired"), ("expires 2026-12-24", "today"),
    ("expires 2026-12-25", "future"), ("expires 04/05/26", "unclear"),
    ("expires next month", "future"), ("expired yesterday", "expired"),
    ("expires today", "today"), ("expires tomorrow", "future"),
])
def test_dates(expression, expected):
    from datetime import date
    from backend.workflow.public_context import validity
    assert validity(expression, date(2026, 12, 24)) == expected


def test_saved_validity_and_clauses(public_api):
    client, _ = public_api
    sid = case(client)
    send(client, "Income certificate expires next month", sid)
    send(client, "Admission receipt missing but I have my marksheet", sid)
    path = f"/api/v1/sessions/{sid}"
    assert client.post(path+"/save", json={"consent": True}).is_success
    restored = client.post(path+"/resume").json()["public_scholarship"]
    assert restored["items"][0]["citizen_reported_status"] == "available"
    assert restored["items"][1]["citizen_reported_status"] == "missing"
    assert restored["items"][2]["validity"] == "future"


def test_deadline_projection(public_api, monkeypatch):
    from datetime import date
    from backend.knowledge import public_scholarships as catalog
    client, _ = public_api
    sid = case(client)
    original = catalog.load()
    for day in (5, 6):
        updated = original.model_copy(update={"closing_date": date(2026, 12, day)})
        monkeypatch.setattr(catalog, "load", lambda: updated)
        reply = send(client, "last date kab hai", sid).json()
        report = client.get(f"/api/v1/sessions/{sid}/report?language=hinglish").json()
        for text in (reply["response"], report["spoken_summary"], report["public_scholarship"]["status"]):
            assert f"0{day} Dec 2026" in text


def test_helper_is_not_a_new_applicant(public_api):
    client, _ = public_api
    data = send(client, "My brother helped my son with his studies", case(client)).json()
    assert len(data["public_scholarship"]["conditions"]) == 2
