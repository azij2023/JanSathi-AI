"""Synthetic browser print checks. Keep temporary PDFs outside version control."""
import json
from pathlib import Path
import sys
from time import perf_counter as clock
from playwright.sync_api import sync_playwright
from pypdf import PdfReader

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"pre19_8_audit"))
from replay import START, ORIGINAL, URL, send

dest = Path(sys.argv[1])
with sync_playwright() as pw:
    for channel in ("chrome","msedge"):
        browser = pw.chromium.launch(channel=channel,args=["--use-fake-device-for-media-stream"])
        rows = []
        for probe in ["","Can my wife apply for this scholarship?","Is it possible to apply in 2026-2027?"]:
            p = browser.new_page(viewport={"width":1360,"height":920})
            p.goto(URL)
            p.select_option("#language-select","en")
            p.select_option("#response-language","hinglish")
            for i,t in enumerate(START+[probe] if probe else ORIGINAL):
                data,ms = send(p,t)
                if i==5:
                    assert "1,50,000" in str(data["public_scholarship"])
            for lang in (["en"] if probe else ["en","hi","hinglish"]):
                p.select_option("#language-select",lang)
                start = clock()
                with p.expect_response("**/report?language=*") as r:
                    p.locator('a[href="/report"]:visible').first.click()
                sheet = p.locator(".case-sheet")
                sheet.wait_for()
                body = sheet.inner_text()
                speech = r.value.json()["spoken_summary"]
                middle = clock()
                path = dest/(channel+"-"+str(len(rows))+".pdf")
                assert not path.exists()
                p.pdf(path=path,prefer_css_page_size=True,print_background=True,tagged=True)
                end = clock()
                pdf = PdfReader(path)
                text = " ".join(page.extract_text() for page in pdf.pages)
                links = sorted({a.get_object().get("/A",{}).get("/URI","") for page in pdf.pages
                                for a in page.get("/Annots",[])}-{""})
                if probe:
                    assert not links and all("78%" not in x and "2025-26" not in x for x in (text,body,speech))
                else:
                    assert len(r.value.json()["citizen_information"])==8
                    assert all("4,20,000" in x and "1,50,000" not in x for x in (text,body,speech))
                    assert len(links)==5 and all(url.startswith(("https://svmcm.wb.gov.in/","https://scholarships.gov.in/")) for url in links)
                    assert "missing" in str(r.value.json()["public_scholarship"]["items"])
                rows.append(dict(language=lang,probe=probe,pages=len(pdf.pages),links=links,
                                 nulls=text.count(chr(0)),phrases=[s in text for s in ("आय","प्रमाण","4,20,000","78%")],
                                 report_ms=round(1000*(middle-start)),pdf_ms=round(1000*(end-middle))))
                p.locator(".case-tools a").click()
            p.context.close()
        with (dest/(channel+"-print.json")).open("x") as f:
            json.dump(rows,f)
        print(channel,len(rows),flush=True)
        browser.close()
