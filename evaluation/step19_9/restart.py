"""Run browser checks against two real processes sharing a temporary SQLite file."""
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from verify_step19_7e_restart import server

with tempfile.TemporaryDirectory() as tmp:
    db = Path(tmp)/"test.db"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    proc = subprocess.Popen(["py", "-3.14", "-B", str(here/"browser.py"), str(port), str(db)],
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        for stage in ("saved", "verified"):
            with server(port, db):
                proc.stdin.write("ready\n")
                proc.stdin.flush()
                assert proc.stdout.readline().strip() == stage
        assert proc.wait(timeout=45) == 0
        print("Chrome and Edge restart checks passed")
    finally:
        if proc.poll() is None:
            proc.terminate()
            proc.wait(timeout=30)
