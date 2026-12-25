"""Offline browser control test. Fake capture, mocked ASR outputs, simulated provider."""
from base64 import b64encode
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
from playwright.sync_api import expect, sync_playwright
from pilot import root, url, window

sys.path.insert(0,str(root/"evaluation"))
import verify_step19_6_browser as fixture

assert os.getenv("GROQ_API_KEY") == " " and os.getenv("CITIZEN_INTELLIGENCE_MODE") == "local"
server = """
import os, pytest, uvicorn
from pathlib import Path
from backend.tests.synthetic_provider import simulate, enabled
from backend.intelligence import llm, experiment
from backend import config
assert not config.GROQ_API_KEY
with pytest.MonkeyPatch.context() as patch:
    patch.setattr(llm, "get_groq_client", lambda: pytest.fail("network"))
    enabled(patch, Path(os.environ["DATABASE_PATH"]).with_suffix(".test"))
    simulate(patch)
    patch.setattr(experiment, "remaining_wait", lambda: 0)
    uvicorn.run("backend.main:app",host="127.0.0.1",port=int(os.environ["PILOT_PORT"]),access_log=False)
"""


def verify(browser, port, owner):
    p = window(browser, port, owner)
    calls = []
    p.on("request", lambda r: calls.append(r) if r.url.endswith("/chat") else None)
    p.goto(url)
    p.select_option("#language-select","en")
    p.select_option("#response-language","hinglish")
    p.select_option("#microphone-language","hinglish")
    p.select_option("#transcript-display","both")
    p.locator(".synthetic-consent input").check()
    p.evaluate(fixture.DEVICE, b64encode(fixture.fixture("hi01")).decode())
    assert p.evaluate("String(navigator.mediaDevices.getUserMedia).includes('createMediaStreamDestination')")
    count = []

    def intercept(route):
        retry = bool(count)
        count.append(1)
        route.fulfill(json=dict(success=True,transcript="नहीं" if retry else "مرحبا",
            roman_transcript="nahi" if retry else None, language_probability=None, detected_language=None,
            effective_language="hi", requested_language="hi" if retry else "hinglish",
            hindi_retry=retry,task="transcribe",model="base",output_script="Devanagari" if retry else "Arabic",
            processing_time_ms=10,audio_duration_seconds=2,speech_detected=True,
            review_reasons=[] if retry else ["unexpected_script"]))

    p.route("**/api/v1/transcribe",intercept)
    mic = p.locator(".microphone-button")
    mic.click()
    p.wait_for_function("window.finished === true")
    mic.click()
    box = p.locator("#citizen-message")
    expect(box).to_have_value("مرحبا")
    expect(p.locator(".voice-notice[role=alert]")).to_be_visible()
    box.fill("Edited draft")
    p.locator(".hindi-retry").click()
    expect(p.locator(".transcript-actions")).to_be_visible()
    expect(box).to_have_value("Edited draft")
    assert len(count)==2 and not calls
    p.reload(wait_until="networkidle")
    p.select_option("#response-language","hinglish")
    p.locator(".synthetic-consent input").check()
    sample=json.loads(Path(__file__).with_name("cases.json").read_text(encoding="utf8"))["incident"]
    box.fill(sample)
    proof=p.locator(".voice-approval input")
    proof.check()
    box.fill(sample+" ")
    expect(proof).not_to_be_checked()
    box.fill("My account number is 123456789")
    proof.check()
    box.press("Enter")
    expect(p.locator(".voice-approval [role=alert]")).to_be_visible()
    assert not calls
    box.fill(sample)
    proof.check()
    with p.expect_response("**/api/v1/chat") as r:
        box.press("Enter")
    assert r.value.json()["processing_route"]=="simulated"
    box.fill("Haan, sahi hai!")
    with p.expect_response("**/api/v1/chat") as r:
        p.locator(".send-local").click()
    assert r.value.request.post_data_json["local_only"] and len(calls)==2
    assert r.value.json()["expected_answer"]["field"]=="public_domicile"


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    owner=str(uuid.uuid4())
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0))
        port=sock.getsockname()[1]
    proc=subprocess.Popen([root/"backend/.venv/Scripts/python.exe","-B","-c",server],
        cwd=root,env=dict(os.environ,PILOT_PORT=str(port),JANSATHI_VOICE_PILOT="reviewed",
        DATABASE_PATH=str(Path(tmp)/"test.db"), JANSATHI_PILOT_OWNER_SHA256=hashlib.sha256(owner.encode()).hexdigest()),
        creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        for _ in range(80):
            assert proc.poll() is None
            try:
                with socket.create_connection(("127.0.0.1",port),timeout=.3):
                    break
            except OSError:
                time.sleep(.5)
        for ch in ("chrome","msedge"):
            b=pw.chromium.launch(channel=ch,args=["--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
            verify(b,port,owner)
            b.close()
            print(ch,"passed")
    finally:
        proc.terminate()
        proc.wait(timeout=15)
