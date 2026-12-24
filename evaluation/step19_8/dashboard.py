"""Check content and interactions on loopback. Use preview for the production guard."""
from playwright.sync_api import sync_playwright, expect
import sys

preview = "preview" in sys.argv
base = "http://127.0.0.1:" + ("4173" if preview else "5173")
with sync_playwright() as pw:
    for channel in ("chrome","msedge"):
        b = pw.chromium.launch(channel=channel,args=["--use-fake-device-for-media-stream"])
        p = b.new_page()
        errors = []
        p.on("response",lambda r: errors.append(r.status) if r.status>=400 else None)
        p.on("pageerror",lambda exc:errors.append(type(exc).__name__))
        p.goto(base+"/evaluation",wait_until="networkidle")
        if preview:
            expect(p.get_by_role("tab")).to_have_count(0)
            expect(p.locator("main")).to_contain_text("Not evaluated")
            for route in ("/demo","/speech-test"):
                p.goto(base+route,wait_until="networkidle")
                expect(p.locator("main")).to_be_empty()
        else:
            for cycle in range(2):
                if cycle:
                    p.reload(wait_until="networkidle")
                tabs = p.get_by_role("tab")
                expect(tabs).to_have_count(6)
                for i in range(6):
                    tabs.nth(i).click()
                    panel = p.get_by_role("tabpanel")
                    expect(panel).not_to_contain_text("Loading",timeout=20000)
                    if i==0:
                        expect(panel).to_contain_text("Step 19.8")
                    if i==1:
                        panel.get_by_text("Expand relationships").click()
                        panel.get_by_text("Collapse relationships").wait_for()
                    if i==4:
                        panel.get_by_text("Show latency").click()
                        panel.get_by_text("Show hit rates").wait_for()
                    assert len(panel.inner_text())>60
        print(channel,"errors",errors)
        assert not errors
        b.close()
