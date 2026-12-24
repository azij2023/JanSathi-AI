"""Original citizen site. Compare exactly what the UI sends and what /report shows."""
from pathlib import Path
import sys
import json
from playwright.sync_api import sync_playwright

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent/"pre19_8_audit"))
from replay import START, ORIGINAL, URL, send

unclear = "Mere paas haaee pramaan patra nahi hai"
clear = unclear.replace("haaee", "aay")
near = unclear.replace("haaee", "haay")
branches = [[unclear, "Haan"], [unclear, "aay pramaan patra"], [unclear, clear],
            [near], [near.replace("nahi ", "")], [near.replace("haay", "laay")], [clear]]


def observe(p, text):
    with p.expect_request("**/api/v1/chat") as request:
        answer, ms = send(p, text)
    assert request.value.post_data_json["message"] == text
    card = answer["public_scholarship"] or {}
    question = answer.get("expected_answer") or {}
    return dict(reply=answer["response"], field=question.get("field"), ms=ms,
                options=[x["value"] for x in question.get("options", [])],
                buttons=p.locator(".answer-options button").all_inner_texts(),
                visible=p.locator(".scholarship-card h4 + p").all_inner_texts(),
                status={x["document_id"]:x["citizen_reported_status"] for x in card.get("items", [])})


with sync_playwright() as pw:
    for ch in ("chrome", "msedge"):
        b = pw.chromium.launch(channel=ch, args=["--use-fake-device-for-media-stream"])
        with (Path(sys.argv[1])/(ch+"-documents.jsonl")).open("x", encoding="utf8") as out:
            for detour, index in [(False,-1)] + [(d,i) for d in (False, True) for i in range(len(branches))]:
                p = b.new_page()
                p.goto(URL)
                for control, value in [("language-select","en"), ("response-language","hinglish"),
                                       ("transcript-display","both"), ("microphone-language","hinglish")]:
                    p.select_option("#"+control, value)
                for msg in START + (ORIGINAL[6:8] if detour else []):
                    send(p, msg)
                steps = [observe(p, msg) for msg in (ORIGINAL[6:] if index < 0 else branches[index])]
                with p.expect_response("**/report?language=*") as report:
                    p.locator('a[href="/report"]:visible').first.click()
                p.locator(".case-sheet").wait_for()
                print(json.dumps(dict(detour=detour, branch=index, steps=steps,
                                      facts=p.locator(".case-facts").all_inner_texts(),
                                      speech=report.value.json()["spoken_summary"]), ensure_ascii=False),
                      file=out, flush=True)
                p.context.close()
        b.close()
