"""Windows-only synthetic English smoke test through MediaRecorder and the running local model.

Use local Chrome, Playwright and Windows System.Speech. No microphone, files or chat.
Hindi mode on English input tests the decoder request. It cannot measure Hindi accuracy.
"""
from base64 import b64encode
import subprocess

from playwright.sync_api import expect, sync_playwright

SAMPLE = """
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice('Microsoft David Desktop')
$m = New-Object System.IO.MemoryStream
$s.SetOutputToWaveStream($m)
$s.Speak('My son is in class eleven. Our annual family income is one hundred and fifty thousand rupees.')
$s.SetOutputToNull()
[Console]::OpenStandardOutput().Write($m.ToArray(), 0, $m.Length)
$s.Dispose()
$m.Dispose()
"""

# Feed the local sample to an isolated audio stream instead of a hardware device.
DEVICE = """async bytes => {
  const ctx = new AudioContext()
  const buffer = await ctx.decodeAudioData(Uint8Array.from(atob(bytes), c => c.charCodeAt(0)).buffer)
  navigator.mediaDevices.getUserMedia = async () => {
    await ctx.resume()
    const dest = ctx.createMediaStreamDestination()
    const source = ctx.createBufferSource()
    source.buffer = buffer
    source.connect(dest)
    window.finished = false
    source.onended = () => { window.finished = true }
    source.start(ctx.currentTime + 0.25)
    return dest.stream
  }
}"""


def run():
    audio = subprocess.check_output(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", SAMPLE])
    assert audio.startswith(b"RIFF")
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", headless=True)
        for path, lang in [("/", "en"), ("/demo", "auto"), ("/demo", "hi")]:
            page = browser.new_page()
            page.goto("http://127.0.0.1:5173" + path, wait_until="networkidle")
            page.evaluate(DEVICE, b64encode(audio).decode("ascii"))
            page.select_option("#microphone-language", lang)
            mic = page.locator(".microphone-button")
            mic.click()
            page.locator(".voice-status--recording").wait_for()
            page.wait_for_function("window.finished === true")
            with page.expect_response("**/api/v1/transcribe", timeout=95000) as received:
                mic.click()
            assert received.value.ok
            data = received.value.json()
            assert data["requested_language"] == lang and data["task"] == "transcribe"
            assert data["model"] == "base" and data["speech_detected"]
            assert data["effective_language"] == ("en" if lang == "auto" else lang)
            assert data["detected_language"] == ("en" if lang == "auto" else None)
            expect(page.locator("#citizen-message")).to_have_value(data["transcript"])
            assert not page.locator(".citizen-message").count()
            if lang == "hi" and data["output_script"] == "Latin":
                assert "unexpected_script" in data["review_reasons"]
            print(path, lang, data["effective_language"], data["output_script"], data["processing_time_ms"],
                  data["review_reasons"], flush=True)
            page.close()
        browser.close()


if __name__ == "__main__":
    run()
