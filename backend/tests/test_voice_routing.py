"""Model boundary checks use synthetic PCM and decoder doubles. No provider or recordings."""
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock
import wave

from fastapi.testclient import TestClient
import pytest

from backend.main import app
from backend.voice import transcription
from backend.voice.quality import assess_output


def stereo_wav():
    buf = BytesIO()
    with wave.open(buf, "wb") as audio:
        audio.setnchannels(2)
        audio.setsampwidth(2)
        audio.setframerate(48000)
        audio.writeframes(b"\x01\x00" * 2 * 48000)
    return buf.getvalue()


def request(language, **extra):
    return TestClient(app).post("/api/v1/transcribe", data={"language": language, **extra},
                                files={"audio": ("voice.wav", stereo_wav(), "audio/wav")})


def decoder(monkeypatch, text, effective, **scores):
    model = Mock()
    model.transcribe.return_value = (iter([SimpleNamespace(text=text, **scores)]),
                                     SimpleNamespace(language=effective, language_probability=0.93))
    monkeypatch.setattr(transcription, "_MODEL", model)
    return model.transcribe


@pytest.mark.parametrize("language,hint,effective,text,script", [
    ("hi", "hi", "hi", "मेरा बेटा पढ़ता है।", "Devanagari"),
    ("en", "en", "en", "My son studies.", "Latin"),
    ("auto", None, "hi", "मेरे घर", "Devanagari"),
    ("auto", None, "en", "Class eleven", "Latin"),
    ("hinglish", "hi", "hi", "Class eleven", "Latin"),
    ("hinglish", "hi", "hi", "कक्षा 11 English", "mixed"),
])
def test_multipart_to_decoder(monkeypatch, language, hint, effective, text, script):
    call = decoder(monkeypatch, text, effective)
    body = request(language).json()
    assert call.call_count == 1
    assert call.call_args.args[0].shape == (16000,)
    assert call.call_args.kwargs == dict(language=hint, task="transcribe", vad_filter=True, beam_size=5,
                                          condition_on_previous_text=False)
    assert body["requested_language"] == language and body["effective_language"] == effective
    assert body["task"] == "transcribe" and body["output_script"] == script
    assert body["detected_language"] == (None if hint else effective)
    assert body["language_probability"] == (None if hint else 0.93)
    assert body["transcript"] == text and not body["review_reasons"] and not body["hindi_retry"]


@pytest.mark.parametrize("text,language,issue", [
    ("میرا بیٹا", "hi", "unexpected_script"), ("मेरा بیٹا", "hi", "unexpected_script"),
    ("यह हिन्दी है", "en", "unexpected_script"), ("deadluck", "hi", "unexpected_script"),
    ("ककककककक", "hi", "repetition"), ("बेटा है। बेटा है। बेटा है।", "hi", "repetition"),
    ("I am here, I am here, I am here", "en", "repetition"), ("", "hi", "empty"),
])
def test_warnings_never_rewrite(monkeypatch, caplog, text, language, issue):
    call = decoder(monkeypatch, text, language)
    body = request(language).json()
    assert body["transcript"] == text
    assert issue in body["review_reasons"]
    assert call.call_count == 1
    if text:
        assert text not in caplog.text


def test_automatic_arabic_is_flagged_without_silent_retry(monkeypatch):
    call = decoder(monkeypatch, "میرا بیٹا", "ur")
    data = request("auto").json()
    assert data["detected_language"] == "ur" and data["output_script"] == "Arabic"
    assert "unexpected_script" in data["review_reasons"]
    assert call.call_count == 1


def test_english_mishearing_stays_verbatim(monkeypatch):
    decoder(monkeypatch, "deadluck", "en")
    assert request("en").json()["transcript"] == "deadluck"


def test_hindi_retry_is_one_forced_decode(monkeypatch):
    call = decoder(monkeypatch, "میرا بیٹا", "hi")
    assert request("auto", retry_hindi="true").status_code == 422
    data = request("hi", retry_hindi="true").json()
    assert data["hindi_retry"] and data["review_reasons"] == ["unexpected_script"]
    assert call.call_count == 1
    assert call.call_args.kwargs["language"] == "hi"
    assert call.call_args.kwargs["task"] == "transcribe"
    assert call.call_args.kwargs["temperature"] == 0
    assert call.call_args.kwargs["no_repeat_ngram_size"] == 6


def test_force_mismatch_is_withheld(monkeypatch):
    call = decoder(monkeypatch, "do not return", "en")
    r = request("hi")
    assert r.status_code == 500 and "do not return" not in r.text
    assert call.call_count == 1


@pytest.mark.parametrize("score", [dict(avg_logprob=-2), dict(no_speech_prob=0.94), dict(compression_ratio=4)])
def test_decoder_warning(score):
    assert "weak_audio" in assess_output("मेरा बेटा", "hi", None, [SimpleNamespace(**score)])[1]


def test_language_confidence_is_separate_from_transcript_quality():
    assert "uncertain_language" in assess_output("Hello", "en", 0.2, [])[1]
    assert assess_output("Class 11 में 1000000", "hi", None, []) == ("mixed", ())
    assert assess_output("150000", "hi", None, []) == ("none", ())


def test_no_speech_has_no_detected_language(monkeypatch):
    decoder(monkeypatch, "   ", "en")
    data = request("auto").json()
    assert data["review_reasons"] == ["empty"] and not data["speech_detected"]
    assert data["detected_language"] is None and data["language_probability"] is None
