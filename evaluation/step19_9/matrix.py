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


def check(client, row, detour):
    sid = case(client)
    if detour:
        for msg in ("Kahan apply karna hai?", "Last date kab hai?"):
            send(client,msg,sid)
    entry = routes.workflow.memory.entries[UUID(sid)]
    start = entry.state.model_copy(deep=True)
    steps = []
    for text,field,status in [[row["text"],row["field"],row["status"]]] + ([row["follow"]] if row["follow"] else []):
        reply = send(client,text,sid,language=row["lang"]).json()
        t = entry.state
        report = client.get(f"/api/v1/sessions/{sid}/report?language=en").raise_for_status().json()
        card = report["public_scholarship"]
        q = reply.get("expected_answer") or {}
        observed = t.document_statuses.get(row["key"], "unknown")
        shown = next((x["citizen_reported_status"] for x in card["items"] if x["document_id"]==row["key"]),None)
        errors = []
        if observed!=status or shown!=status or (status=="unknown" and t.document_statuses):
            errors.append("status")
        if field!=t.pending_field or field!=q.get("field"):
            errors.append("question")
        if (t.collected_facts!=start.collected_facts or t.confirmed_facts!=start.confirmed_facts
                or t.fact_provenance!=start.fact_provenance or t.correction_history!=start.correction_history):
            errors.append("profile")
        if status=="missing" and row["key"]=="income certificate":
            if not all(k in report["spoken_summary"].lower() for k in ("income certificate","missing","school")):
                errors.append("speech")
            if "school" not in card["next_action"].lower():
                errors.append("action")
        steps.append(dict(errors=errors,field=t.pending_field,document=t.public_document,
                          status=observed,shown=shown,reply=reply["response"],
                          choices=[x["value"] for x in q.get("options",[])],action=card["next_action"]))
    return steps


with TestClient(app) as client:
    rows = [check(client,row,detour) for detour in (False,True) for row in cases]
with Path(sys.argv[2]).open("x",encoding="utf8") as f:
    json.dump(rows,f,ensure_ascii=False,indent=1)
print(sum(all(not s["errors"] for s in r) for r in rows),len(rows))
