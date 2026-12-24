"""Same-author paired local HTTP, workflow and report checks."""
from hashlib import sha256
import json
import logging
from pathlib import Path
import sys
from uuid import UUID

here = Path(__file__).resolve().parent
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from backend.tests.test_safe_public import case, send
from backend.tests.test_public_scholarships import app, config, routes, SQLiteSessions, TestClient, Workflow

logging.disable(logging.CRITICAL)
assert config.CITIZEN_SERVICE_MODE=="public" and not config.GROQ_API_KEY
for name,digest in json.loads((here/"freeze.json").read_text()).items():
    assert sha256((here/name).read_bytes().replace(b"\r\n",b"\n")).hexdigest()==digest
cases = json.loads((here/"cases.json").read_text(encoding="utf8"))
routes.workflow = Workflow(routes._generate, repository=SQLiteSessions(config.DATABASE_PATH))


keys = ("income_amount", "income_period", "income_owner")


# Supplemental instrumentation. No change to the frozen scorer.
from backend.intelligence.normalization import income_amount_mentions, interpret_income


def trace(client, messages):
    sid = None
    rows = []
    for text in messages:
        response = send(client, text, sid).json()
        sid = response["session_id"]
        t = routes.workflow.memory.entries[UUID(sid)].state
        report = client.get(f"/api/v1/sessions/{sid}/report?language=en").raise_for_status().json()
        rows.append(dict(text=text, mentions=[m.value for m in income_amount_mentions(text)],
                         classification=interpret_income(text).status, reply=response["response"],
                         active=t.pending_field, options=[o["value"] for o in
                             (response.get("expected_answer") or {}).get("options", [])],
                         draft=getattr(t, "income_draft", None) and t.income_draft.model_dump(),
                         certificate=t.certificate_stage, facts=t.collected_facts,
                         confirmed=sorted(t.confirmed_facts), uncertain=sorted(t.uncertain_facts),
                         conflicts=t.conflicting_facts, provenance=t.fact_provenance,
                         documents=t.document_statuses, support=t.support_requested,
                         report={r["field"]:r["value"] for r in report["citizen_information"]},
                         summary=report["spoken_summary"]))
    return rows


turns = cases[0]["turns"]
a = turns[1]
branches = [turns[:6], [a], turns[:2], [turns[0], "yes", a],
            [a.replace("aae", "aay")], [a.replace("aae", "income")],
            [a.replace("dedh lakh", "150000")], [cases[5]["turns"][0]],
            ["मेरे परिवार की सालाना आय डेढ़ लाख रुपये है"]]
if len(sys.argv) > 3:
    audio = json.loads(Path(sys.argv[3]).read_text(encoding="utf8"))[0]
    branches.append([c["sent"] for c in audio["captures"] if "sent" in c])
if len(sys.argv) > 4:
    stream = json.loads(Path(sys.argv[4]).read_text(encoding="utf8"))[0]
    branches.insert(-1, [c["sent"] for c in stream["captures"][:5]])
with TestClient(app) as client:
    rows = [trace(client, branch) for branch in branches]
with Path(sys.argv[2]).open("x", encoding="utf8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)
