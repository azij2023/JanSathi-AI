"""Edge comparison and Chrome responsive dashboard. Fake audio devices only."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from playwright.sync_api import sync_playwright, expect

import verify_step19_6_browser as prior
from prepare_step19_6 import ROOT

SHOTS = ROOT.parent/"docs"/"step19-7b"


def page_for(browser, errors):
    page = browser.new_page(viewport=dict(width=1360,height=960))
    page.on("pageerror",lambda e:errors.append(type(e).__name__))
    page.on("console",lambda m:errors.append(m.type) if m.type=="error" else None)
    page.on("response",lambda r:errors.append(r.status) if r.status>=400 else None)
    page.on("requestfailed",lambda r:errors.append(r.failure) if "ABORTED" not in str(r.failure) else None)
    return page


def main():
    SHOTS.mkdir(exist_ok=True)
    prior.SHOTS = SHOTS
    errors = []
    with sync_playwright() as pw:
        def launch(channel):
            return pw.chromium.launch(channel=channel,headless=True,args=[
                "--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
        chrome = launch("chrome")
        page = page_for(chrome,errors)
        page.goto(prior.URL+"/evaluation", wait_until="networkidle")
        page.locator("#ev-benchmarks").click()
        panel = page.locator(".ev-speech")
        panel.locator("table").wait_for()
        panel.get_by_text("Indian speech · 19.7B").click()
        expect(panel).to_contain_text("25 runs per model")
        panel.locator("select").nth(1).select_option("hinglish")
        panel.locator("select").nth(3).select_option("en")
        expect(panel).to_contain_text("30 runs per model")
        page.wait_for_timeout(500)
        panel.screenshot(path=SHOTS/"dashboard.png")
        page.set_viewport_size(dict(width=390,height=844))
        panel.locator("select").first.select_option("human")
        expect(panel).to_contain_text("5 runs per model")
        page.wait_for_timeout(600)
        assert page.evaluate("document.body.scrollWidth <= innerWidth")
        panel.screenshot(path=SHOTS/"mobile.png")
        chrome.close()
        print("Chrome passed", flush=True)
        edge = launch("msedge")
        page = page_for(edge,errors)
        comparisons = []
        def measure(response):
            if "/speech-test/hi01?" in response.url and response.request.method=="POST":
                comparisons.extend({k:r[k] for k in ("model","initialization_ms","wall_ms","processing_time_ms")}
                                   for r in response.json()["results"])
        page.on("response",measure)
        prior.lab(page)
        assert len(comparisons)==2
        page.get_by_text("Next",exact=True).click()
        page.locator(".st-controls select").last.select_option("hindi_trio")
        page.locator("input[type=file]").set_input_files(str(prior.CACHE/"hi02.wav"))
        page.get_by_role("button",name="Run comparison").click()
        page.locator(".st-results dl").nth(2).wait_for(timeout=185000)
        expect(page.locator(".st-results article").last).to_contain_text("150000")
        expect(page.locator(".st-results [role=alert]")).to_contain_text("Models disagree")
        prior.capture(page,"trio")
        page.set_viewport_size(dict(width=390,height=844))
        prior.capture(page,"trio-mobile")
        page.get_by_text("Delete clip").click()
        page.get_by_text("Use additional Step 19.7B prompts").click()
        expect(page.get_by_text("Test 1 of 5")).to_be_visible()
        page.close()
        with TemporaryDirectory() as tmp:
            prior.ROOT = Path(tmp)
            prior.journey(edge,page_for(edge,errors))
            turns = json.loads((prior.ROOT/"step19_6_journey.json").read_text())
        edge.close()
    assert not errors,errors
    (ROOT/"step19_7b_browser.json").write_text(json.dumps(dict(comparison=comparisons,
        journey=turns),indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    main()
