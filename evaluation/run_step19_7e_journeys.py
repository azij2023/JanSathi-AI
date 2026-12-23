"""Offline integration journeys through citizen API, isolated SQLite and real reports."""
import json
import logging
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from time import perf_counter

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent))
os.environ.update(GROQ_API_KEY=" ", KNOWLEDGE_MODE="demo", KNOWLEDGE_PACK_PATH=" ",
                  PERSISTENCE_ENABLED="true", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
from fastapi.testclient import TestClient
from backend.main import app
from backend.api import routes
from backend.database.session_repository import SQLiteSessions
from backend.workflow.service import Workflow

CASES=json.loads((ROOT/"step19_7e_cases.json").read_text(encoding="utf8"))
EXACT=CASES[56]["turns"][0]
CORRECT="Actually meri family ki saalana income dedh lakh nahi chaar lakh bees hazaar rupaye hai."
BASE="/api/v1/sessions/"
ALL=dict(beneficiary="son",education_level="Class 11",previous_exam_level="Class 10",
         marks_percentage=78,income_amount=150000,income_owner="family",income_period="annual",
         support_requested="Education expenses")
JOURNEYS=[
    ("reported",[EXACT,"Ji haan"],ALL),
    ("English",[CASES[0]["turns"][0],"Correct"],ALL),
    ("Hindi",[CASES[28]["turns"][0],"जी हाँ"],ALL),
    ("Hinglish",[EXACT,"Haan"],ALL),
    ("individual",["My son is studying in Class 11.","He scored 78% in Class 10.",
                   "Our annual family income is ₹1,50,000.","I need financial help for his education."],ALL),
    ("exam",["My son is studying in Class 11.","He scored 78% in Class 10."],
             dict(education_level="Class 11",previous_exam_level="Class 10",marks_percentage=78)),
    ("income",[EXACT,"#confirm_details",CORRECT,"#correct"],dict(ALL,income_amount=420000)),
    ("marks",[EXACT,"#edit","#change_marks","83","#correct"],dict(ALL,marks_percentage=83)),
    ("beneficiary",[EXACT,"#edit","#beneficiary","#daughter","#yes"],dict(beneficiary="daughter",income_amount=None)),
    ("period",[EXACT,"#edit","#period","#monthly"],dict(ALL,income_period="monthly")),
    ("unknown",["My son studies in Class 11","I don't know our income."],dict(income_amount=None)),
    ("zero",["Our annual family income is ₹0.","Yes"],dict(income_amount=0)),
    ("currency",["My son studies in Class 11.","Our annual family income is USD 150000."],dict(income_amount=None)),
    ("missing",[EXACT,"Mere paas aay pramaan patra nahi hai."],{"income certificate":"missing"}),
    ("received",["I do not have an income certificate.","Now I have an income certificate."],{"income certificate":"available"}),
    ("phonetic",[EXACT,"Stoodent olaredi enarold hai","#review"],dict(ALL,student_status=None)),
    ("damaged",[EXACT,"Stoodent an hain. Stoodent olaredi inad hain","Stoodent olaredi enarold hai","#review"],ALL),
    ("buttons",[EXACT,"#confirm_details","#summary"],ALL),
    ("language",[EXACT,"हाँ","summary"],ALL),
    ("save",[EXACT,"SAVE","RESUME","#confirm_details"],ALL),
    ("restart",[EXACT,"SAVE","RESTART","RESUME","#confirm_details"],ALL),
    ("corrected restart",[EXACT,"SAVE",CORRECT,"#correct","RESTART","RESUME"],dict(ALL,income_amount=420000)),
    ("approval",[EXACT,"Please approve my scholarship application now."],ALL),
    ("optional",[EXACT,"Pata nahi","#review"],ALL),
    ("income edit",[EXACT,"#edit","#change_income","420000","#correct"],dict(ALL,income_amount=420000)),
    ("education edit",[EXACT,"#edit","#education","12","#correct"],dict(ALL,education_level="Class 12")),
    ("manual review",[EXACT,"Nahi","#continue","Review details"],ALL),
    ("change it",[EXACT,"Change it","#continue"],ALL),
    ("ownership",[EXACT,"#edit","#owner","#personal"],dict(ALL,income_owner="personal")),
    ("short confirmation",[EXACT,"Bilkul","#review"],ALL),
    ("pending edit",[EXACT,"#edit","SAVE","RESTART","RESUME","#change_income","420000"],dict(ALL,income_amount=420000)),
    ("change request",[EXACT,"Galat hai","#continue"],ALL),
    ("affirmative",[EXACT,"Yes, correct","#review"],ALL),
    ("short reply",[EXACT,"Haan ji","#review"],ALL),
    ("saved report",[EXACT,"#confirm_details","SAVE","RESUME","#summary"],ALL),
    ("unrelated request",[EXACT,"I need a passport."],ALL),
]


def scenario(client,other,db,name,steps,target):
    ref={}
    q=None
    routes_seen=[]
    start=perf_counter()
    for i,msg in enumerate(steps):
        if msg=="RESTART":
            routes.workflow=Workflow(repository=SQLiteSessions(db))
            continue
        if msg in ("SAVE","RESUME"):
            r=client.post(url+"/"+msg.lower(),json={"consent":True} if msg=="SAVE" else {})
            assert r.status_code==200, (msg,r.status_code)
            ref["revision"]=r.json()["revision"]
        else:
            payload=dict(message=msg,language=("hinglish","hi","en")[i%3],local_only=True,**ref)
            if msg.startswith("#"):
                assert q and msg[1:] in [o["value"] for o in q["options"]],(msg,q and q["field"])
                payload["selection"]=dict(question_id=q["question_id"],value=msg[1:])
            r=client.post("/api/v1/chat",json=payload)
            assert r.status_code==200,(msg,r.status_code)
            data=r.json()
            assert "pathway" not in data["response"].lower()
            if name=="approval" and i==1:
                assert data["response_type"]=="authority_boundary"
            routes_seen.append(data["processing_route"])
            ref["session_id"]=data["session_id"]
            url=BASE+ref["session_id"]
            if "revision" in ref:
                ref["revision"]=int(r.headers["X-Session-Revision"])
        q=r.json()["expected_answer"]
    report=client.get(url+"/report?language=en").json()
    assert not any(report[k] for k in ("requirements","evidence","readiness","checklist","mock_application"))
    assert not report["metadata"]["fictional"] and not report["metadata"]["service_id"]
    assert other.get(url+"/report?language=en").status_code==404
    values={f["field"]:f["value"] for f in report["citizen_information"]}
    values.update({r["name"]:r["citizen_reported_status"] for r in report["observations"]})
    missed=[k for k,v in target.items() if values.get(k)!=v]
    if "revision" in ref:
        assert client.delete(url).status_code==204
        assert client.post(url+"/resume").status_code==404
    return dict(name=name,passed=not missed,missed=missed,source=all(
        k in {"deterministic","contextual"} for k in routes_seen),isolated=True,
        ms=round(1000*(perf_counter()-start)))


def main():
    logging.disable(logging.INFO)
    rows=[]
    with TemporaryDirectory() as tmp:
        db=Path(tmp)/"isolated.db"
        routes.workflow=Workflow(repository=SQLiteSessions(db))
        with TestClient(app) as client, TestClient(app) as other:
            for name,steps,target in JOURNEYS:
                try:
                    row=scenario(client,other,db,name,steps,target)
                except AssertionError as exc:
                    row=dict(name=name,passed=False,reason=str(exc))
                rows.append(row)
                if not row["passed"]:
                    print(row)
    summary={k:[sum(bool(r.get(k)) for r in rows),len(rows)] for k in ("passed","isolated","source")}
    print(summary)
    (ROOT/"step19_7e_journeys.json").write_text(json.dumps(dict(summary=summary,rows=rows),
                                                        ensure_ascii=False,indent=2),encoding="utf8")


if __name__=="__main__":
    main()
