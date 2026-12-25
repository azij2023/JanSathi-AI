"""Offline fresh-session report comparison against a selected checkout."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from backend.main import app
from backend import config
from fastapi.testclient import TestClient

assert not config.GROQ_API_KEY and config.CITIZEN_INTELLIGENCE_MODE == "local"
cases = json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))
rows = []
with TestClient(app) as client:
    for text in cases["live"] + [cases["incident"]] + cases["challenge"]:
        d = client.post("/api/v1/chat", json=dict(message=text, language="hinglish",
                                                 local_only=True)).raise_for_status().json()
        data = client.get("/api/v1/sessions/" + d["session_id"] + "/report?language=en").json()
        rows.append(dict(route=d["processing_route"], question=(d.get("expected_answer") or {}).get("field"),
                         fields={v["field"]:v["value"] for v in data["citizen_information"]}))
Path(sys.argv[2]).write_text(json.dumps(rows, indent=2),encoding="utf8")
