"""Known live audit only. Use fresh profiles and a new output location."""
import json
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from verify_step19_7f_browser import INITIAL, FOLLOWUP, CORRECTION, URL, send

START = [INITIAL, "Details sahi hain", FOLLOWUP, "West Bengal", "2025-26", "WBBSE"]
ORIGINAL = START + ["Kahan apply karna hai?", "Last date kab hai?", "Mere paas aay pramaan patra nahi hai",
                    "Aur koi option hai?", "Kya scholarship pakka milegi?", CORRECTION]


def replay(channel, path, selected=()):
    assert not path.exists()
    rows = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=channel, args=["--use-fake-device-for-media-stream"])
        cases = json.loads((HERE / "cases.json").read_text(encoding="utf8"))
        for case in [{"id": 0, "turns": ORIGINAL}] + cases:
            i = case["id"]
            if selected and i not in selected:
                continue
            row = dict(id=i, errors=[], turns=[])
            p = browser.new_page()
            p.on("pageerror", lambda e: row["errors"].append(type(e).__name__))
            p.on("response", lambda r: row["errors"].append(r.status) if r.status >= 400 else None)
            p.goto(URL)
            for key, val in [("language-select","en"), ("response-language","hinglish"),
                             ("microphone-language","hinglish"), ("transcript-display","both")]:
                p.select_option("#"+key,val)
            for message in (START if 1 <= i <= 35 else []) + case["turns"]:
                if i == 24 and message == case["turns"][-1]:
                    p.select_option("#response-language","en")
                data, ms = send(p, message)
                row["turns"].append([data["response"],(data.get("expected_answer") or {}).get("field"),ms])
            card = data.get("public_scholarship") or {}
            row.update(kind=data["response_type"], route=card.get("route"), conditions=card.get("comparisons"),
                       items=[[x["document_id"],x["citizen_reported_status"],x["validity"],x["conflicting_status"]]
                              for x in card.get("items",[]) if x["citizen_reported_status"]!="unknown" or x["validity"]])
            if i in (0,1,2,3,4,5,6,11,14,23,31,33):
                with p.expect_response("**/report?language=*") as response:
                    p.locator('a[href="/report"]:visible').first.click()
                report = response.value.json()
                p.locator(".case-sheet").wait_for()
                row.update(spoken=report["spoken_summary"],facts=p.locator(".case-facts").all_inner_texts(),
                           visible=p.locator(".case-sheet .scholarship-card").all_inner_texts())
            p.context.close()
            rows.append(row)
            path.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding="utf8")
            if i%10==0:
                print(channel,i,flush=True)
        browser.close()


if __name__ == "__main__":
    replay(sys.argv[1], Path(sys.argv[2]), {int(x) for x in sys.argv[3:]})
