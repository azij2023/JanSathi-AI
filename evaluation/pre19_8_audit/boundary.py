"""Probe a live public case with synthetic inputs. PDF bytes stay in memory."""
from io import BytesIO
import sys

from playwright.sync_api import sync_playwright, expect
from pypdf import PdfReader

from replay import START, URL, send


def check(browser):
    page = browser.new_page()
    page.goto(URL)
    page.select_option("#language-select", "en")
    page.select_option("#response-language", "en")
    welcome = page.locator(".assistant-message").all_inner_texts()
    for msg in START:
        send(page, msg)
    card = page.locator(".scholarship-card")
    expect(card).to_contain_text("78%")
    page.locator('a[href="/report"]:visible').first.click()
    expect(page.locator(".case-sheet")).to_contain_text("78%")
    page.locator(".case-tools a").click()
    page.locator(".speech-replay-button").last.click()
    controls = page.locator(".speech-playback-controls")
    expect(controls).to_be_visible()
    # Hold the real reply until we have checked the in-flight view.
    delayed = []

    def hold(route):
        delayed.append((route, route.fetch()))

    page.route("**/api/v1/chat", hold)
    field = page.locator("#citizen-message")
    field.fill("My goddaughter needs help")
    field.press("Enter")
    expect(card).to_have_count(0)
    expect(controls).to_have_count(0)
    for _ in range(200):
        if delayed:
            break
        page.wait_for_timeout(50)
    route, response = delayed.pop()
    assert not response.json()["public_scholarship"]
    route.fulfill(response=response)
    expect(page.locator(".assistant-message").last).to_contain_text("separate case")
    page.unroute("**/api/v1/chat", hold)
    page.go_back()
    sheet = page.locator(".case-sheet")
    expect(sheet).to_contain_text("separate case")
    with page.expect_response("**/report?language=*") as result:
        page.get_by_role("button", name="Refresh report").click()
    assert "78%" not in result.value.json()["spoken_summary"]
    expect(sheet).not_to_contain_text("78%")
    pdf = PdfReader(BytesIO(page.pdf(prefer_css_page_size=True)))
    body = " ".join(p.extract_text() for p in pdf.pages)
    assert "78%" not in body and "1,50,000" not in body and "separate" in body
    page.locator(".case-tools a").click()
    expect(card).to_have_count(0)
    data, _ = send(page, "same student")
    assert data["public_scholarship"]["conditions"]
    expect(card).to_contain_text("78%")
    page.route("**/api/v1/chat", hold)
    field.fill("Where can I apply?")
    field.press("Enter")
    for _ in range(200):
        if delayed:
            break
        page.wait_for_timeout(50)
    route, response = delayed.pop()
    assert response.json()["public_scholarship"]
    page.once("dialog", lambda dialog: dialog.accept())
    page.locator(".restart-button").click()
    expect(page.locator(".assistant-message")).to_have_text(welcome, use_inner_text=True)
    route.fulfill(response=response)
    page.wait_for_timeout(500)
    expect(card).to_have_count(0)
    expect(page.locator(".assistant-message")).to_have_text(welcome, use_inner_text=True)
    page.context.close()


if __name__ == "__main__":
    with sync_playwright() as pw:
        for channel in sys.argv[1:] or ["chrome", "msedge"]:
            browser = pw.chromium.launch(channel=channel, args=["--use-fake-device-for-media-stream"])
            check(browser)
            print(channel, "passed")
            browser.close()
