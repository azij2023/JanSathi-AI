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


def replay(client, case):
    sid = None
    steps = []
    for message in case["turns"]:
        reply = send(client, message, sid, language=case["lang"]).json()
        sid = reply["session_id"]
        t = routes.workflow.memory.entries[UUID(sid)].state
        report = client.get(f"/api/v1/sessions/{sid}/report?language=en").raise_for_status().json()
        q = reply.get("expected_answer") or {}
        steps.append(dict(reply=reply["response"], field=t.pending_field, kind=q.get("kind"),
                          options=[x["value"] for x in q.get("options", [])],
                          facts=t.collected_facts, confirmed=sorted(t.confirmed_facts),
                          uncertain=sorted(t.uncertain_facts), conflicts=t.conflicting_facts,
                          proposal=getattr(t, "spoken_income", None), provenance=t.fact_provenance,
                          documents=t.document_statuses, support=t.support_requested,
                          spoken=report["spoken_summary"], card=bool(report["public_scholarship"])))
    target = case["expected"]
    if target:
        ok = ([t.collected_facts.get(k) for k in keys] == target
              and "income_amount" in t.confirmed_facts and not steps[-2]["card"])
    else:
        ok = all("income_amount" not in s["facts"] and not s["card"] for s in steps)
    return dict(ok=ok, steps=steps)


with TestClient(app) as client:
    rows = [replay(client, row) for row in cases]
with Path(sys.argv[2]).open("x", encoding="utf8") as f:
    json.dump(rows, f, ensure_ascii=False, indent=1)
print(sum(r["ok"] for r in rows), len(rows))
