"""Run the original journey first and each incident in a fresh browser context."""
import json
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/"pre19_8_audit"))
from replay import ORIGINAL, URL, send

cases = json.loads((here/"cases.json").read_text(encoding="utf8"))
rows = json.loads((here.parent/"step19_8/journeys.json").read_text(encoding="utf8"))
prefix = [s[0] for s in next(r for r in rows if r["id"] == "J-en-1")["turns"][:5]]


def report(p):
    with p.expect_response("**/report?language=*") as response:
        p.locator('a[href="/report"]:visible').first.click()
    p.locator(".case-sheet").wait_for()
    result = response.value.json()
    facts = p.locator(".case-facts").all_inner_texts()
    p.locator(".case-tools a").click()
    return dict(facts=facts, speech=result["spoken_summary"], card=bool(result["public_scholarship"]))


with sync_playwright() as pw:
    for channel in ("chrome", "msedge"):
        browser = pw.chromium.launch(channel=channel, args=["--use-fake-device-for-media-stream"])
        out = Path(sys.argv[1])/(channel+"-live.jsonl")
        with out.open("x", encoding="utf8") as f:
            for i in range(-1, 14):
                p = browser.new_page()
                p.goto(URL)
                p.select_option("#language-select", "en")
                p.select_option("#response-language", "en")
                for text in ORIGINAL if i < 0 else prefix:
                    answer, _ = send(p, text)
                initial = report(p)
                if i >= 0:
                    assert all(x in str(initial["facts"]) for x in ("Class 12","Class 10","64%","Daughter"))
                turns = []
                for text in cases[i]["turns"] if i >= 0 else []:
                    if text.startswith("@"):
                        with p.expect_response("**/chat") as chosen:
                            p.locator(".answer-options button").first.press("Enter")
                        answer = chosen.value.json()
                        assert chosen.value.request.post_data_json["local_only"]
                        ms = None
                    else:
                        answer, ms = send(p, text)
                    turns.append(dict(reply=answer["response"], field=(answer.get("expected_answer") or {}).get("field"), ms=ms))
                final = report(p) if turns else initial
                print(json.dumps(dict(index=i, initial=initial, turns=turns, final=final), ensure_ascii=False), file=f, flush=True)
                p.context.close()
        browser.close()
