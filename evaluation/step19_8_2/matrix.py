"""Frozen same-author HTTP and raw-state probes. No session identifiers in output."""
import json
from hashlib import sha256
from pathlib import Path
from uuid import UUID
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from backend.tests.test_public_scholarships import app, config, routes, TestClient, SQLiteSessions, Workflow

assert config.CITIZEN_SERVICE_MODE == "public" and not config.GROQ_API_KEY
for name, digest in json.loads((here/"freeze.json").read_text()).items():
    assert sha256((here/name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == digest
rows = json.loads((here.parent/"step19_8/journeys.json").read_text(encoding="utf8"))
prefix = [s[0] for s in next(r for r in rows if r["id"] == "J-en-1")["turns"][:5]]
cases = json.loads((here/"cases.json").read_text(encoding="utf8"))


def run(client, case):
    sid = None
    turns = []
    for i, text in enumerate(prefix + case["turns"]):
        body = dict(message=text, session_id=sid, language=case["lang"], local_only=True)
        if text.startswith("@"):
            body["selection"] = dict(question_id=answer["expected_answer"]["question_id"], value=text[1:])
        answer = client.post("/api/v1/chat", json=body).raise_for_status().json()
        sid = answer["session_id"]
        if i < 4:
            continue
        t = routes.workflow.memory.entries[UUID(sid)].state
        report = client.get(f"/api/v1/sessions/{sid}/report?language="+case["lang"]).raise_for_status().json()
        card = answer["public_scholarship"]
        score = t.collected_facts.get("marks_percentage")
        if i == 4:
            original = t.model_copy(deep=True)
            assert score == 64 and card
            continue
        final = i == 4 + len(case["turns"])
        expected = case["score"] if final else case.get("intermediate",64)
        field = case["field"] if final else ("public_route" if "intermediate" in case else "public_marks")
        hidden = field != "public_route"
        errors = []
        def check(ok, key):
            if not ok:
                errors.append(key)
        check(score == expected, "score")
        check(t.pending_field == field, "prompt")
        check(t.document_statuses.get("income certificate") == ("missing" if final and case["missing"] else None), "proof")
        check(len(t.correction_history)-len(original.correction_history) ==
              (i-4 if "intermediate" in case else int(expected != 64)), "history")
        for key, value in original.collected_facts.items():
            if key != "marks_percentage" or expected == 64:
                check(t.collected_facts.get(key)==value and t.fact_provenance.get(key)==original.fact_provenance.get(key)
                      and (key in t.confirmed_facts)==(key in original.confirmed_facts), "preserve:"+key)
        check(bool(card) != hidden and card == report["public_scholarship"], "projection")
        if hidden:
            check("%" not in report["spoken_summary"] and not report["citizen_information"], "speech")
        else:
            check(card and card["conditions"][0]["value"] == expected and f"{expected}%" in report["spoken_summary"], "comparison")
        turns.append(dict(score=score, stage=t.marks_stage, proposed=t.proposed_marks, field=t.pending_field,
                          documents=t.document_statuses, history=len(t.correction_history), errors=errors,
                          compared=bool(card), reply=answer["response"], speech=report["spoken_summary"]))
    return turns


routes.workflow = Workflow(routes._generate, repository=SQLiteSessions(config.DATABASE_PATH))
with TestClient(app) as client:
    results = [run(client, case) for case in cases]
with Path(sys.argv[2]).open("x", encoding="utf8") as f:
    json.dump(results, f, ensure_ascii=False, indent=1)
print("Complete", sum(all(not s["errors"] for s in r) for r in results), len(results))
