"""Verify two real backend processes with a single isolated temporary database."""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter,sleep
import httpx

ROOT=Path(__file__).resolve().parent
EXACT=json.loads((ROOT/"step19_7e_cases.json").read_text(encoding="utf8"))[56]["turns"][0]


@contextmanager
def server(port,db):
    env=dict(os.environ,GROQ_API_KEY=" ",DATABASE_PATH=str(db),PERSISTENCE_ENABLED="true",
             APP_ENV="production",KNOWLEDGE_MODE="demo",KNOWLEDGE_PACK_PATH=" ",
             DEMO_JOURNEY_ENABLED="false",EVALUATION_ENABLED="false",SPEECH_TEST_ENABLED="false",
             HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1")
    start=perf_counter()
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","backend.main:app","--host","127.0.0.1",
        "--port",str(port),"--no-access-log"],cwd=ROOT.parent,env=env,
        creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    try:
        with httpx.Client(base_url=f"http://127.0.0.1:{port}",trust_env=False,timeout=30) as client:
            while perf_counter()-start<90 and proc.poll() is None:
                try:
                    if client.get("/health").is_success:
                        break
                except httpx.ConnectError:
                    pass
                sleep(.1)
            else:
                raise RuntimeError("Backend unavailable")
            yield client,round(1000*(perf_counter()-start))
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=30)


def main():
    with TemporaryDirectory() as tmp:
        db=Path(tmp)/"only-test.db"
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        with server(port,db) as (c,init):
            first=c.post("/api/v1/chat",json=dict(message=EXACT,language="hinglish",local_only=True))
            session=first.raise_for_status().json()["session_id"]
            url="/api/v1/sessions/"+session
            assert c.post(url+"/save",json={"consent":True}).is_success
            cookies=httpx.Cookies(c.cookies)
            assert c.post("/api/v1/demo/start").status_code==404
            assert c.get("/api/v1/evaluation/parity").status_code==404
        with server(port,db) as (c,second):
            assert c.post(url+"/resume").status_code==404
            c.cookies.update(cookies)
            resumed=c.post(url+"/resume").raise_for_status().json()
            q=resumed["expected_answer"]
            assert q["field"]=="details"
            confirmed=c.post("/api/v1/chat",json=dict(session_id=session,revision=resumed["revision"],
                message="Confirm details",language="en",local_only=True,
                selection=dict(question_id=q["question_id"],value="confirm_details")))
            confirmed.raise_for_status()
            report=c.get(url+"/report?language=en").raise_for_status()
            rows=report.json()["citizen_information"]
            assert len(rows)==8 and all(r["status"]=="confirmed" for r in rows)
            assert c.delete(url).status_code==204
            result=dict(startup_ms=init,restart_ms=second,chat_ms=round(1000*first.elapsed.total_seconds(),2),
                confirm_ms=round(1000*confirmed.elapsed.total_seconds(),2),
                report_ms=round(1000*report.elapsed.total_seconds(),2),confirmed=len(rows),demo_blocked=True)
            print(result)
            (ROOT/"step19_7e_restart.json").write_text(json.dumps(result,indent=2),encoding="utf8")


if __name__=="__main__":
    main()
