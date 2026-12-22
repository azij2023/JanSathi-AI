"""Chrome routing and cleanup checks only. Simulated device and transcription replies."""
import re

from playwright.sync_api import expect, sync_playwright


def exercise(browser, path):
    page = browser.new_page(viewport=dict(width=1280, height=960))
    errors, calls, held = [], [], []
    page.on("pageerror", lambda error: errors.append(type(error).__name__))
    page.on("console", lambda msg: errors.append(msg.type) if msg.type == "error" else None)
    page.add_init_script("""const openMic = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices)
    window.tracks = []
    navigator.mediaDevices.getUserMedia = async options => {
      window.constraints = options.audio
      const stream = await openMic(options)
      tracks.push(...stream.getTracks())
      return stream
    }""")
    mode = "ok"

    def respond(route):
        raw = route.request.post_data_buffer
        language = re.search(rb'name="language"\r\n\r\n(\w+)', raw).group(1).decode()
        retry = b'name="retry_hindi"\r\n\r\ntrue' in raw
        calls.append((language, retry))
        auto = language == "auto"
        effective = "ur" if auto else language
        bad = (auto or mode == "bad") and not retry
        text = "میرا بیٹا" if bad else "मेरा बेटा" if language == "hi" else "deadluck"
        data = dict(success=True, transcript=text, requested_language=language, effective_language=effective,
                    detected_language=effective if auto else None, audio_duration_seconds=1, processing_time_ms=100,
                    model="base", language_probability=0.7 if auto else None, task="transcribe", speech_detected=True,
                    review_reasons=["unexpected_script"] if bad else [], hindi_retry=retry,
                    output_script="Arabic" if bad else "Devanagari" if language == "hi" else "Latin")
        if mode == "hold":
            held.append((route, data))
        else:
            route.fulfill(json=data)

    page.route("**/api/v1/transcribe", respond)
    page.goto("http://127.0.0.1:5173" + path, wait_until="networkidle")
    ui = page.locator("#language-select")
    mic = page.locator("#microphone-language")
    reply = page.locator("#response-language")
    button = page.locator(".microphone-button")
    box = page.locator("#citizen-message")
    cancel = page.locator(".voice-cancel-button")
    clear = page.locator(".voice-retry-button")
    retry = page.locator(".hindi-retry")

    def record(*, switch=False):
        previous = len(calls)
        button.click()
        page.locator(".voice-status--recording").wait_for()
        expect(mic).to_be_disabled()
        if switch:
            ui.select_option("en")
        page.wait_for_timeout(400)
        with page.expect_request("**/api/v1/transcribe"):
            button.click()
        if mode == "hold":
            page.locator(".voice-status--processing").wait_for()
        else:
            page.locator(".voice-status--transcribed").wait_for()
        assert len(calls) == previous + 1
        assert page.evaluate("tracks.every(track => track.readyState === 'ended')")

    expect(mic).to_have_value("auto")
    mic.select_option("hi")
    for interface in ("en", "hi", "hinglish"):
        ui.select_option(interface)
        expect(mic).to_have_value("hi")
        record()
        assert calls[-1] == ("hi", False)
        expect(box).to_have_value("मेरा बेटा")
        clear.click()
    constraints = page.evaluate("window.constraints")
    assert constraints["channelCount"]["ideal"] == 1
    assert all(constraints[key]["ideal"] for key in ("noiseSuppression", "echoCancellation", "autoGainControl"))

    mode = "bad"
    record(switch=True)
    assert calls[-1] == ("hi", False)
    expect(page.locator(".voice-notice[role=alert]")).to_be_visible()
    expect(box).to_have_value("میرا بیٹا")
    page.locator(".recognition-details summary").click()
    assert "Arabic" in page.locator(".recognition-details").inner_text()
    assert "میرا" not in page.locator(".recognition-details").inner_text()
    retry.click()
    expect(page.locator(".transcript-actions")).to_be_visible()
    assert calls[-1] == ("hi", True)
    expect(retry).to_have_count(0)
    expect(box).to_have_value("میرا بیٹا")
    page.locator(".transcript-actions button").first.click()
    expect(box).to_have_value("मेरा बेटा")
    clear.click()
    mode = "ok"
    mic.select_option("auto")
    box.fill("existing draft")
    record()
    assert calls[-1] == ("auto", False)
    page.locator(".transcript-actions button").last.click()
    expect(box).to_have_value("existing draft")

    mic.select_option("en")
    record()
    assert calls[-1] == ("en", False)
    page.locator(".transcript-actions button").first.click()
    expect(box).to_have_value("deadluck")
    before = len(calls)
    button.click()
    page.locator(".voice-status--recording").wait_for()
    cancel.click()
    assert page.evaluate("tracks.every(track => track.readyState === 'ended')")
    assert len(calls) == before
    mode = "hold"
    record()
    cancel.click()
    expect(box).to_have_value("deadluck")
    route, data = held.pop()
    route.fulfill(json={**data, "transcript": "stale"})
    page.wait_for_timeout(250)
    expect(box).to_have_value("deadluck")
    expect(page.locator(".transcript-actions")).to_have_count(0)
    expect(page.locator(".citizen-message")).to_have_count(0)
    page.set_viewport_size(dict(width=375, height=850))
    ui.select_option("hi")
    assert page.evaluate("document.body.scrollWidth <= innerWidth")

    for choice, expected in [("follow", "hi"), ("en", "en"), ("hinglish", "hinglish"), ("hi", "hi")]:
        reply.select_option(choice)
        expect(mic).to_have_value("en")
        box.fill("I need a scholarship")
        with page.expect_response("**/chat", timeout=90000) as response:
            box.press("Enter")
        assert response.value.request.post_data_json["language"] == expected
        assert response.value.ok and response.value.json()["language"] == expected
        expect(page.locator(".send-button")).to_be_enabled()

    if path == "/demo":
        with page.expect_response("**/api/v1/demo/reset"):
            page.locator(".demo-actions a").click()
    else:
        page.on("dialog", lambda dialog: dialog.accept())
        with page.expect_response("**/api/v1/chat/reset"):
            page.locator(".restart-button").click()
    assert not errors, errors
    page.close()
    print(path, "passed with simulated capture,", len(calls), "transcription requests", flush=True)


if __name__ == "__main__":
    with sync_playwright() as pw:
        chrome = pw.chromium.launch(channel="chrome", headless=True, args=[
            "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        for route in ("/", "/demo"):
            exercise(chrome, route)
        chrome.close()
