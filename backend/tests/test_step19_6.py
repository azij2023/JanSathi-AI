"""No network, model weights, saved sessions, or hardware input required."""
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock
import wave

from fastapi.testclient import TestClient
import pytest

from backend import config
from backend.api import speech_test as lab
from backend.main import app
from backend.voice import transcription as service
from backend.voice.audio_validation import decode_audio
from backend.voice.roman import roman_hindi
from backend.voice.scoring import compare, entities, errors, normalized

URL = "/api/v1/speech-test"
COMPARE = URL + "/hi01?language=hi&model=both"


def short():
    buf = BytesIO()
    with wave.open(buf, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(8000)
        stream.writeframes(b"\x00\x03" * 2100)
    return buf.getvalue()


@pytest.fixture
def decoder(monkeypatch):
    for key in ["_MODEL", "_TARGET", "_EFFECTIVE", "_MODEL_INITIALIZATION_MS"]:
        monkeypatch.setattr(service, key, None)
    monkeypatch.setattr(config, "WHISPER_MODEL", "small")
    monkeypatch.setattr(config, "WHISPER_FALLBACK_BASE", True)
    spy = Mock()
    spy.return_value.transcribe.side_effect = lambda samples, **kwargs: (
        [SimpleNamespace(text="हाँ")], SimpleNamespace(language="hi", duration_after_vad=.25))
    monkeypatch.setattr(service, "WhisperModel", spy)
    return spy


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(config, "APP_ENV", "development")
    monkeypatch.setattr(config, "SPEECH_TEST_ENABLED", True)
    return TestClient(app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 3456))


def submit(client, payload=None, content_type="audio/wav", path=COMPARE):
    return client.post(path, content=short() if payload is None else payload, headers={"Content-Type": content_type})


@pytest.mark.parametrize("name,expected", [("Small ", "small"), ("base", "base"), ("small.en", "base"),
                                            ("large", "base"), ("", "base"), ("tiny", "tiny")])
def test_model_options(name, expected):
    assert config.whisper_model(name) == expected


def test_short_and_singleton(decoder):
    audio = decode_audio(short())
    assert audio.signal.source_rate == 8000 and audio.samples.size == 4200
    for _ in range(2):
        result = service._transcribe_sync(audio, "hi")
        assert result.model == result.requested_model == "small"
        assert result.transcript == "हाँ"
    assert decoder.call_count == 1
    assert decoder.call_args.kwargs["device"] == "cpu" and decoder.call_args.kwargs["compute_type"] == "int8"


def test_manual_development_retry_swaps_then_restores(decoder, monkeypatch):
    monkeypatch.setattr(config, "WHISPER_MODEL", "base")
    monkeypatch.setattr(config, "APP_ENV", "development")
    monkeypatch.setattr(config, "WHISPER_SMALL_HINDI_RETRY", True)
    clip = decode_audio(short())
    first = service._transcribe_sync(clip, "auto")
    retry = service._transcribe_sync(clip, "hi", True)
    after = service._transcribe_sync(clip, "hi")
    assert first.model == after.model == "base"
    assert first.hindi_retry_model == retry.model == retry.requested_model == "small"
    assert retry.hindi_retry and retry.effective_language == "hi"
    assert decoder.call_args_list[1].kwargs["local_files_only"]
    assert [call.args[0] for call in decoder.call_args_list] == ["base", "small", "base"]
    monkeypatch.setattr(config, "APP_ENV", "production")
    assert service._transcribe_sync(clip, "hi", True).model == "base"


def test_retry_fallback_is_visible(decoder, monkeypatch):
    monkeypatch.setattr(config, "WHISPER_MODEL", "base")
    monkeypatch.setattr(config, "APP_ENV", "development")
    monkeypatch.setattr(config, "WHISPER_SMALL_HINDI_RETRY", True)
    decoder.side_effect = [MemoryError(), decoder.return_value]
    result = service._transcribe_sync(decode_audio(short()), "hi", True)
    assert result.model == "base" and result.requested_model == "small"


def test_low_memory_fallback(decoder):
    decoder.side_effect = [MemoryError("hidden"), decoder.return_value]
    for _ in range(2):
        reply = service._transcribe_sync(decode_audio(short()), "hi")
        assert (reply.requested_model, reply.model) == ("small", "base")
    assert [call.args[0] for call in decoder.call_args_list] == ["small", "base"]


def test_fallback_disabled(decoder, monkeypatch):
    monkeypatch.setattr(config, "WHISPER_FALLBACK_BASE", False)
    decoder.side_effect = MemoryError()
    with pytest.raises(service.TranscriptionServiceError, match="model_unavailable"):
        service._get_model()
    assert decoder.call_count == 1


def test_manual_comparison_uses_same_pcm_and_no_fallback(decoder, client, caplog):
    assert len(client.get(URL+"/references").json()["cases"]) == 60
    response = submit(client)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    base, small = response.json()["results"]
    assert [base["model"], small["model"]] == ["base", "small"]
    assert base["roman"] == small["roman"] == "Haan"
    a, b = decoder.return_value.transcribe.call_args_list
    assert a.args[0] is b.args[0]
    assert "हाँ" not in caplog.text
    decoder.side_effect = MemoryError("secret")
    response = submit(client, path=COMPARE.replace("both", "base"))
    assert response.json()["results"] == [dict(model="base", error="model_unavailable")]
    assert "secret" not in response.text


@pytest.mark.parametrize("block", ["production", "disabled", "host", "origin", "site", "client"])
def test_guard(client, monkeypatch, block):
    if block == "production":
        monkeypatch.setattr(config, "APP_ENV", "production")
    elif block == "disabled":
        monkeypatch.setattr(config, "SPEECH_TEST_ENABLED", False)
    elif block == "site":
        client.headers["sec-fetch-site"] = "cross-site"
    elif block == "client":
        client = TestClient(app, base_url="http://localhost", client=("192.0.2.8", 1))
    else:
        client.headers[block] = "example.org" if block == "host" else "https://example.org"
    assert client.get(URL+"/references").status_code == 404
    assert submit(client).status_code == 404


def test_bounded_media(client, monkeypatch, decoder):
    assert submit(client, content_type="text/plain").status_code == 415
    assert submit(client, b"").status_code == 415
    assert submit(client, b"RIFFinvalid").status_code == 422
    assert submit(client, path=COMPARE.replace("both", "large")).status_code == 422
    assert submit(client, path=COMPARE.replace("hi01", "other")).status_code == 404
    with lab._BUSY:
        assert submit(client).status_code == 429
    monkeypatch.setattr(config, "WHISPER_MAX_AUDIO_SECONDS", .1)
    assert submit(client).status_code == 422
    monkeypatch.setattr(config, "WHISPER_MAX_FILE_BYTES", 3)
    assert submit(client).status_code == 413
    decoder.assert_not_called()


def test_rates_do_not_hide_transcript_differences():
    scored = errors("अठहत्तर प्रतिशत", "78%")
    assert scored["wer"] == [2, 2] and scored["normalized_wer"] == [0, 2]
    assert errors("yes", "no no no")["wer"] == [3, 1]
    assert errors("yes", "")["cer"] == [3, 3]
    assert normalized("चार लाख बीस हजार रुपये") == normalized("₹4,20,000")
    assert normalized("gyarahvin") == normalized("ग्यारहवीं")
    assert normalized("नहीं") != normalized("हाँ")
    assert normalized("deadluck") != normalized("डेढ़ लाख")
    case = dict(reference="I scored 78%.", expected={"marks_percentage": 78})
    assert compare(case, "I scored 87%.")["mismatches"] == ["marks_percentage"]


def test_metrics_count_targets_and_ignore_cold_latency():
    from evaluation.score_step19_6 import metrics
    case = dict(reference="I scored 78%.", expected={"marks_percentage": 78})
    row = dict(id="demo", condition="clean", review_reasons=[], processing_time_ms=500,
               audio_duration_seconds=2.0, transcript="I scored 78%.", cold=False)
    wrong = dict(row, transcript="I scored 60%.", cold=True, processing_time_ms=9000)
    result = metrics([(case, row), (case, wrong)])
    assert result["warm"] == 1 and result["median_ms"] == result["p95_ms"] == 500
    assert result["rtf"] == .25
    assert result["rates"]["numeric"] == [1, 2, 50]
    assert result["rates"]["f1"] == [2, 4, 50]
    assert "negation" not in result["rates"]
    control = metrics([({}, dict(row, condition="control"))])
    assert control["rates"]["hallucination"] == [1, 1, 100]
    assert control["rates"]["f1"] == [0, 0, None]


def test_speech_dashboard_projects_only_aggregates(client, monkeypatch):
    from backend.evaluation import routes
    monkeypatch.setattr(config, "EVALUATION_ENABLED", True)
    monkeypatch.setattr(config, "KNOWLEDGE_MODE", "demo")
    monkeypatch.setattr(config, "KNOWLEDGE_PACK_PATH", None)
    artifact = dict(hardware="CPU", recommendation="base", startup={}, transcript="hidden",
                    groups=[dict(model="base", source="human", language="hi", mode="hi",
                                 count=1, warm=1, condition="clean", median_ms=2, p95_ms=2, rtf=.1,
                                 rates={"wer": [0, 2, 0]}, transcript="hidden")])
    monkeypatch.setattr(routes, "artifact", lambda name: artifact)
    path = "/api/v1/evaluation/speech"
    response = client.get(path)
    assert response.status_code == 200 and "hidden" not in response.text
    assert response.headers["cache-control"] == "no-store"
    monkeypatch.setattr(config, "EVALUATION_ENABLED", False)
    assert client.get(path).status_code == 404


def test_spoken_request_for_approval():
    assert entities("क्या आप मेरा आवेदन स्वीकृत करेंगे?")["intent"] == "official_approval_request"


def test_script_and_context():
    assert entities("haan ji", True)["answer"] == "yes"
    assert entities("नहीं जी", True)["answer"] == "no"
    assert entities("मेरे पास इनकम सर्टिफिकेट नहीं है") == {"doc:income certificate": "missing"}
    assert entities("I have identity proof") == {"doc:identity proof": "available"}
    assert entities("उसके क्लास टेन में 78 परसेंट मार्क्स आए थे")["marks_percentage"] == 78
    assert roman_hindi("क्लास इलेवन") == "Class eleven"
    assert roman_hindi("ابهام") is None
