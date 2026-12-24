"""Replay individual editable drafts on the original website. No audio."""
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/"pre19_8_audit"))
from replay import URL, ORIGINAL, send
stream = json.loads((here.parent/"step19_9/speech.json").read_text(encoding="utf8"))
drafts = [x["sent"] for x in stream["post"]["voice"][0]["captures"][:5]]
first, income = drafts[:2]
controls = [drafts+["150000"], [income], [first,income], [first,"yes",income]]
controls += [[income.replace("aae", k)] for k in ("aay","income")]
controls += [[income.replace("dedh lakh","150000")], ["मेरे परिवार की सालाना आए डेढ़ लाख रुपये हैं"],
             ["मेरे परिवार की सालाना आय डेढ़ लाख रुपये है"]]

with sync_playwright() as pw:
    for ch in ("chrome","msedge"):
        b = pw.chromium.launch(channel=ch,args=["--use-fake-device-for-media-stream"])
        with (Path(sys.argv[1])/(ch+"-profile.jsonl")).open("x",encoding="utf8") as f:
            for i,branch in enumerate([ORIGINAL]+controls):
                p = b.new_page()
                p.goto(URL)
                for k,v in [("language-select","en"),("response-language","hinglish"),("transcript-display","both")]:
                    p.select_option("#"+k,v)
                steps=[]
                for text in branch:
                    with p.expect_request("**/api/v1/chat") as req:
                        a,ms=send(p,text)
                    assert req.value.post_data_json["message"]==text
                    q=a.get("expected_answer") or {}
                    row=dict(reply=a["response"],field=q.get("field"),kind=q.get("kind"),ms=ms,
                             options=[x["value"] for x in q.get("options",[])],
                             buttons=p.locator(".answer-options button").all_inner_texts())
                    steps.append(row)
                    if not i and text!=branch[-1]:
                        continue
                    with p.expect_response("**/report?language=*") as res:
                        p.locator('a[href="/report"]:visible').first.click()
                    p.locator(".case-sheet").wait_for()
                    row.update(facts=p.locator(".case-facts").all_inner_texts(),spoken=res.value.json()["spoken_summary"])
                    p.locator(".case-tools a").click()
                print(json.dumps(steps,ensure_ascii=False),file=f,flush=True)
                p.context.close()
        b.close()
