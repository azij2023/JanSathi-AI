"""Offline test harness. Starts two isolated processes and never opens the SDK transport."""
from pathlib import Path
import os
import socket
import subprocess
import sys
import time
import tempfile
import httpx

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1]))
from backend import config

assert not config.GROQ_API_KEY and config.CITIZEN_SERVICE_MODE == "public"

if len(sys.argv) > 1:
    import pytest
    import uvicorn
    from backend.tests.synthetic_provider import simulate, citizen, CASES
    from backend.intelligence import llm

    with pytest.MonkeyPatch.context() as patch:
        simulate(patch)
        patch.setattr(llm, "get_groq_client", lambda: pytest.fail("forbidden"))
        original = citizen._send

        async def dispatch(args):
            if CASES["extra"][7] in args["messages"][1]["content"]:
                raise TimeoutError()
            return await original(args)

        patch.setattr(citizen, "_send", dispatch)
        uvicorn.run("backend.main:app", host="127.0.0.1", port=int(sys.argv[1]), access_log=False)
else:
    with tempfile.TemporaryDirectory() as tmp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = str(sock.getsockname()[1])
        db = str(Path(tmp)/"browser.db")
        child = subprocess.Popen(["py","-3.14","-B",str(here/"browser.py"), port, db],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        try:
            for label in ("saved","verified"):
                proc = subprocess.Popen([sys.executable, __file__, port],
                    env=dict(os.environ,DATABASE_PATH=db), creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                try:
                    with httpx.Client(trust_env=False) as client:
                        for _ in range(180):
                            if proc.poll() is not None:
                                raise RuntimeError("Mock server exited")
                            try:
                                if client.get("http://127.0.0.1:"+port+"/health").is_success:
                                    break
                            except httpx.ConnectError:
                                time.sleep(.5)
                        else:
                            raise TimeoutError()
                    child.stdin.write("ready\n")
                    child.stdin.flush()
                    assert child.stdout.readline().strip() == label
                finally:
                    proc.terminate()
                    proc.wait(timeout=30)
            assert child.wait(timeout=45) == 0
            print("Both simulated browser journeys verified")
        finally:
            if child.poll() is None:
                child.stdin.close()
                child.terminate()
                child.wait(timeout=30)
