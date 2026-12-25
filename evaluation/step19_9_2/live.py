"""Optional synthetic browser run. Requires an independently verified Free backend."""
from pathlib import Path
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
cases = json.loads((here/"cases.json").read_text(encoding="utf8"))
if os.getenv("RUN_VERIFIED_FREE_EXPERIMENT") != "yes" or os.getenv("GROQ_API_KEY","").strip():
    raise SystemExit("Use a clean client shell only after verifying the Free organization and limits.")
url = "http://127.0.0.1:5173"
status = "http://127.0.0.1:8000/api/v1/citizen-intelligence"


def send(page, text):
    start = time.perf_counter()
    box = page.locator("#citizen-message")
    box.fill(text)
    with page.expect_response("**/api/v1/chat") as response:
        box.press("Enter")
    r = response.value
    assert r.ok and r.request.post_data_json["synthetic_consent"]
    data = r.json()
    row = dict(route=data["processing_route"], reason=data.get("processing_reason"),
               field=(data.get("expected_answer") or {}).get("field"),
               ms=round(1000*(time.perf_counter()-start)))
    print(json.dumps(row), file=out, flush=True)
    return row


with Path(sys.argv[1]).open("x",encoding="utf8") as out, sync_playwright() as pw:
    b = pw.chromium.launch(channel="chrome",args=["--use-fake-device-for-media-stream"])
    previous = 0
    for index in cases["live"] + [-(i+1) for i in cases["live_extra"]]:
        p = b.new_page()
        if not p.request.get(status).json()["enabled"]:
            break
        p.goto(url)
        p.select_option("#response-language","hinglish")
        p.select_option("#transcript-display","both")
        p.locator(".synthetic-consent input").check()
        time.sleep(max(0, previous + 62 - time.monotonic()))
        text = cases["paragraphs"][index] if index >= 0 else cases["extra"][-index-1]
        print(json.dumps({"case":index}),file=out,flush=True)
        row = send(p,text)
        previous = time.monotonic()
        if row["route"] != "groq_hybrid":
            break
        if row["field"] == "semantic_review":
            send(p,"no")
        p.context.close()
    b.close()
