import sys
import json
from time import perf_counter
from pathlib import Path
from playwright.sync_api import sync_playwright

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pre19_8_audit"))
from replay import URL, ORIGINAL, send

with sync_playwright() as pw:
    for channel in ("chrome","msedge"):
        with (Path(sys.argv[1])/(channel+"-mobile.json")).open("x",encoding="utf8") as out:
            browser = pw.chromium.launch(channel=channel,args=["--use-fake-device-for-media-stream"])
            p = browser.new_page(viewport=dict(width=390,height=844))
            errors = []
            p.on("pageerror",lambda exc:errors.append(type(exc).__name__))
            p.on("response",lambda r:errors.append(r.status) if r.status>=400 else None)
            p.goto(URL)
            for key,val in [('language-select','en'),('response-language','hinglish'),('microphone-language','hinglish'),('transcript-display','both')]:
                p.select_option('#'+key,val)
            times = []
            views = []
            start = perf_counter()
            for text in ORIGINAL:
                data, ms = send(p,text)
                times.append(ms)
                p.wait_for_timeout(300)
                views.append(p.evaluate("""() => {
                  const a=document.querySelector('.scholarship-card h4 + p')
                  const box=a?.getBoundingClientRect()
                  return {visible:a?box.top>=0&&box.bottom<=innerHeight:null,
                    scroll:a?Math.ceil(Math.max(0,-box.top,box.bottom-innerHeight)):null,
                    focused:document.activeElement.id,keyboard:a?a.tabIndex>=0:null,
                    overflow:document.documentElement.scrollWidth>innerWidth}
                }"""))
            total=round((perf_counter()-start)*1000)
            if views[-1]["keyboard"]:
                p.locator(".scholarship-card h4 + p").focus()
                p.keyboard.press("Tab")
                p.keyboard.press("Shift+Tab")
                assert p.locator(".scholarship-card h4 + p").evaluate("a=>a===document.activeElement")
            print(channel,views[-1],flush=True)
            json.dump(dict(times=times,total=total,views=views,errors=errors),out)
            browser.close()
