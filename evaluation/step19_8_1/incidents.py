"""Known incident replay with temporary browser contexts."""
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root/"pre19_8_audit"))
from replay import URL, send, ORIGINAL

rows = {x["id"]:x for x in json.loads((root/"step19_8/journeys.json").read_text(encoding="utf8"))}
with sync_playwright() as pw:
    for ch in sys.argv[2:]:
        b = pw.chromium.launch(channel=ch,args=["--use-fake-device-for-media-stream"])
        runs = {}
        for key in ["original","J-en-1","J-hi-1","J-en-7","J-hi-10","J-hi-3","J-hi-11","J-en-14","J-hi-14","J-hinglish-14"]:
            p = b.new_page()
            p.goto(URL)
            for control,value in [("language-select","en"),("response-language",rows.get(key,{}).get("lang","hinglish")),
                                  ("transcript-display","both"),("microphone-language","hinglish")]:
                p.select_option("#"+control,value)
            runs[key] = steps = []
            for msg in ORIGINAL if key=="original" else [t[0] for t in rows[key]["turns"]]:
                a,ms = send(p,msg)
                steps.append(dict(reply=a["response"],field=(a.get("expected_answer") or {}).get("field"),
                                  card=bool(a.get("public_scholarship")),ms=ms))
            with p.expect_response("**/report?language=*") as res:
                p.locator('a[href="/report"]:visible').first.click()
            p.locator(".case-sheet").wait_for()
            steps[-1].update(spoken=res.value.json()["spoken_summary"],facts=p.locator(".case-facts").all_inner_texts())
            print(ch,key,steps[-1]["field"],steps[-1]["reply"][:58],flush=True)
            p.context.close()
        with (Path(sys.argv[1])/(ch+"-incidents.json")).open("x",encoding="utf8") as f:
            json.dump(runs,f,ensure_ascii=False,indent=1)
        b.close()
