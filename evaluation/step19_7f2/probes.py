"""Supplementary checks against a disposable public loopback server."""
import httpx
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.tests.test_public_scholarships import INITIAL, FOLLOWUP

GROUPS = {
    "switch": ["My son told me that my daughter has a certificate.", "Can she apply too?"],
    "incidental": ["My brother helped my son with his studies"],
    "future": ["My income certificate will expire tomorrow.", "Mera income certificate expire hone wala hai."],
    "expired": ["My income certificate expired last month."],
    "receipt": ["I definitely have an admission receipt."],
    "marks": ["My income certificate is available but my marksheet is missing."],
    "reverse": ["Mere paas marksheet hai par income certificate nahi hai."],
    "safe": ["Mujhe pakka pata hai ki certificate nahi hai.", "Maine pehle scholarship nahi li thi."],
    "authority": ["Kya scholarship pakka milegi?", "Can you guarantee this scholarship?"],
    "fresh": ["I am not applying for renewal, this is fresh."],
    "renewal": ["Fresh nahi renewal hai."],
}


def check(client, group, text):
    sid = None
    for message in (INITIAL, "Details sahi hain", FOLLOWUP, "West Bengal", "2025-26", "WBBSE", text):
        reply = client.post("/api/v1/chat", json=dict(session_id=sid, message=message,
                            language="hinglish", local_only=True)).raise_for_status().json()
        sid = reply["session_id"]
    card = reply["public_scholarship"]
    assert card == client.get(f"/api/v1/sessions/{sid}/report?language=hinglish").raise_for_status().json()["public_scholarship"]
    assert (reply["response_type"] == "authority_boundary") == (group == "authority")
    if group == "switch":
        assert not card
        return
    assert card
    if group in ("renewal", "fresh"):
        assert card["route"] == group
        return
    marks, receipt, income = card["items"][:3]
    if group in ("expired", "future"):
        assert income["validity"] == group
    elif group == "receipt":
        assert receipt["citizen_reported_status"] == "available"
    elif group in ("marks", "reverse"):
        expected = ("missing","available") if group == "marks" else ("available","missing")
        assert (marks["citizen_reported_status"], income["citizen_reported_status"]) == expected


if __name__ == "__main__":
    with httpx.Client(base_url="http://127.0.0.1:8000", trust_env=False, timeout=30) as client:
        assert client.get("/api/v1/citizen-context").json()["mode"] == "public"
        for group, messages in GROUPS.items():
            for text in messages:
                check(client, group, text)
            print(group, len(messages))
