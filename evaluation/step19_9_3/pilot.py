"""Open a private, loopback-only Chrome window. Closing it stops its pilot backend."""
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[2]
url = "http://127.0.0.1:5173"
status = "/api/v1/citizen-intelligence"
server = """
import os, sqlite3, threading, uvicorn
from backend.intelligence import experiment as e
if not e.LEDGER.is_file() or os.getenv('GROQ_LOG') or os.getenv('GROQ_BASE_URL'):
    raise SystemExit(1)
with sqlite3.connect(e.LEDGER.as_uri()+'?mode=ro',uri=True) as db:
    rows = db.execute('SELECT result FROM attempts').fetchall()
if len(rows) != 7 or not e.configured() or e.reserve(False) != 1:
    raise SystemExit(1)
from backend.main import app as api
app = uvicorn.Server(uvicorn.Config(api, host='127.0.0.1',
    port=int(os.environ['PILOT_PORT']), access_log=False, log_config=None))
def stop_on_close():
    import time
    while not os.path.isfile(os.environ['PILOT_STOP']):
        time.sleep(.4)
    app.should_exit = True
threading.Thread(target=stop_on_close, daemon=True).start()
app.run()
"""


def window(browser, port, owner):
    page = browser.new_page()
    page.set_default_timeout(45000)
    page.context.add_cookies([dict(name="jansathi_owner", value=owner, url=url,
                                   httpOnly=True, sameSite="Strict")])
    page.add_init_script("""const open = XMLHttpRequest.prototype.open;
        XMLHttpRequest.prototype.open = function(method, address, ...args) {
          const target = new URL(address, location.href)
          if (target.origin === 'http://127.0.0.1:8000') target.port = '%d'
          return open.call(this, method, target.href, ...args)
        };""" % port)
    return page


def main():
    if sys.argv[1:] != ["--verified-free"] or not __debug__:
        raise SystemExit("Verify Free plan and remaining limits before launching.")
    for path, digest in json.loads(Path(__file__).with_name("freeze.json").read_text()).items():
        if hashlib.sha256((root/path).read_text(encoding="utf8").encode()).hexdigest() != digest:
            raise SystemExit("Trial inputs changed.")
    owner = str(uuid.uuid4())
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        env = dict(os.environ)
        env.pop("GROQ_API_KEY", None)
        env.update(APP_ENV="development", CITIZEN_SERVICE_MODE="public", KNOWLEDGE_MODE="demo",
                   KNOWLEDGE_PACK_PATH=" ", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                   HF_HUB_DISABLE_IMPLICIT_TOKEN="1", PERSISTENCE_ENABLED="true",
                   DATABASE_PATH=str(Path(tmp)/"pilot.db"), PILOT_PORT=str(port),
                   PILOT_STOP=str(Path(tmp)/"stop"),
                   JANSATHI_PILOT_OWNER_SHA256=hashlib.sha256(owner.encode()).hexdigest(),
                   CITIZEN_INTELLIGENCE_MODE="groq_hybrid", GROQ_FREE_VERIFIED="yes",
                   GROQ_MODEL="openai/gpt-oss-20b", GROQ_FREE_RPM="10", GROQ_FREE_TPM="8000",
                   GROQ_FREE_ATTEMPTS="8", GROQ_FREE_TOKENS="48000")
        proc = subprocess.Popen([root/"backend/.venv/Scripts/python.exe","-B","-c",server],
                                env=env, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            browser = pw.chromium.launch(channel="chrome", headless=False,
                                         args=["--use-fake-device-for-media-stream"])
            page = window(browser, port, owner)
            api = f"http://127.0.0.1:{port}"
            for _ in range(45):
                if proc.poll() is not None:
                    raise SystemExit("Pilot unavailable. Check configuration and ledger without resetting it.")
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=.3):
                        break
                except OSError:
                    time.sleep(.5)
            else:
                raise SystemExit("Pilot startup timed out.")
            if page.request.get(api+status).json().get("remaining") != 1:
                raise SystemExit("No manual reservation.")
            page.goto(url)
            page.select_option("#language-select", "en")
            page.select_option("#response-language", "hinglish")
            page.select_option("#transcript-display", "both")
            page.locator(".synthetic-consent input").wait_for()
            assert not page.locator(".synthetic-consent input").is_checked()
            assert page.locator(".pilot-example").is_enabled()
            assert not page.locator("#citizen-message").input_value()
            print("Pilot ready. Close this Chrome window to stop.", flush=True)
            while browser.is_connected() and not page.is_closed() and proc.poll() is None:
                try:
                    page.wait_for_timeout(500)
                except Exception:
                    break
        finally:
            (Path(tmp)/"stop").touch()
            proc.wait(timeout=30)


if __name__ == "__main__":
    main()
