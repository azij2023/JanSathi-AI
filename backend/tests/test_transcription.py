"""Offline tests for the local speech endpoint and service lifecycle."""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
import struct
import time
import wave
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from fastapi import UploadFile
from fastapi.testclient import TestClient

from backend import config
from backend.api import routes
from backend.main import app
from backend.voice import transcription
from backend.voice.audio_validation import AudioValidationError, decode_audio

client = TestClient(app)


def wav_bytes(seconds: float = 0.2, *, sample_rate: int = 16_000, sample: int = 0) -> bytes:
    output = BytesIO()
    with wave.open(output, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)
        audio.writeframes(struct.pack("<h", sample) * int(seconds * sample_rate))
    return output.getvalue()


def result(language: str, *, transcript: str = "नमस्ते JanSathi", speech: bool = True) -> transcription.TranscriptionResult:
    return transcription.TranscriptionResult(
        transcript=transcript,
        detected_language="hi" if speech else None,
        requested_language=language,
        audio_duration_seconds=0.2,
        processing_time_ms=13,
        speech_detected=speech,
        model="base",
        language_probability=0.93 if speech else None,
    )


async def fake_transcribe(_audio, language: str):
    return result(language)


@pytest.mark.parametrize("language", ["hi", "en", "hinglish", "auto"])
def test_valid_audio_upload_for_each_language(language: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(routes, "transcribe_audio", fake_transcribe)
    response = client.post(
        "/api/v1/transcribe",
        files={"audio": ("speech.wav", wav_bytes(), "audio/wav")},
        data={"language": language},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["transcript"] == "नमस्ते JanSathi"
    assert body["requested_language"] == language
    assert body["speech_detected"] is True
    assert body["model"] == "base"


def test_audio_upload_defaults_to_automatic_language(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(routes, "transcribe_audio", fake_transcribe)
    response = client.post("/api/v1/transcribe", files={"audio": ("speech.wav", wav_bytes(), "audio/wav")})
    assert response.status_code == 200
    assert response.json()["requested_language"] == "auto"


def test_empty_audio_is_rejected() -> None:
    response = client.post("/api/v1/transcribe", files={"audio": ("empty.wav", b"", "audio/wav")})
    assert response.status_code == 400


def test_invalid_audio_is_rejected() -> None:
    response = client.post("/api/v1/transcribe", files={"audio": ("bad.wav", b"not an audio file", "audio/wav")})
    assert response.status_code == 400


def test_unsupported_audio_track_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    def unsupported(_payload: bytes):
        raise AudioValidationError("unsupported")

    monkeypatch.setattr(routes, "decode_audio", unsupported)
    response = client.post("/api/v1/transcribe", files={"audio": ("video.bin", b"valid-sized-data", "application/octet-stream")})
    assert response.status_code == 415


def test_missing_audio_is_rejected() -> None:
    response = client.post("/api/v1/transcribe", data={"language": "en"})
    assert response.status_code == 422


def test_invalid_language_is_rejected() -> None:
    response = client.post(
        "/api/v1/transcribe",
        files={"audio": ("speech.wav", wav_bytes(), "audio/wav")},
        data={"language": "fr"},
    )
    assert response.status_code == 422


def test_oversized_upload_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(config, "WHISPER_MAX_FILE_BYTES", 100)
    response = client.post("/api/v1/transcribe", files={"audio": ("speech.wav", wav_bytes(), "audio/wav")})
    assert response.status_code == 413


def test_decoded_duration_limit_is_enforced() -> None:
    response = client.post(
        "/api/v1/transcribe",
        files={"audio": ("long.wav", wav_bytes(30.1), "audio/wav")},
    )
    assert response.status_code == 413


def test_transcription_timeout_returns_gateway_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    async def slow_transcribe(_audio, language: str):
        await asyncio.sleep(0.02)
        return result(language)

    monkeypatch.setattr(config, "WHISPER_TIMEOUT_SECONDS", 0.001)
    monkeypatch.setattr(routes, "transcribe_audio", slow_transcribe)
    response = client.post("/api/v1/transcribe", files={"audio": ("speech.wav", wav_bytes(), "audio/wav")})
    assert response.status_code == 504
    assert "Traceback" not in response.text


def test_silence_and_empty_model_output_are_reported_without_sending_chat(monkeypatch: pytest.MonkeyPatch) -> None:
    async def silent_transcribe(_audio, language: str):
        return result(language, transcript="", speech=False)

    groq_path = Mock(side_effect=AssertionError("speech endpoint must not call chat/Groq"))
    monkeypatch.setattr(routes, "transcribe_audio", silent_transcribe)
    monkeypatch.setattr(routes, "generate_reply", groq_path)
    response = client.post("/api/v1/transcribe", files={"audio": ("silence.wav", wav_bytes(), "audio/wav")})
    assert response.status_code == 200
    assert response.json()["speech_detected"] is False
    assert response.json()["transcript"] == ""
    groq_path.assert_not_called()


@pytest.mark.parametrize(
    ("kind", "status"),
    [("model_unavailable", 503), ("transcription_failed", 500)],
)
def test_service_failures_are_safe_and_use_expected_status(
    kind: str, status: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def failed_transcribe(_audio, _language: str):
        raise transcription.TranscriptionServiceError(kind)

    monkeypatch.setattr(routes, "transcribe_audio", failed_transcribe)
    response = client.post("/api/v1/transcribe", files={"audio": ("speech.wav", wav_bytes(), "audio/wav")})
    assert response.status_code == status
    assert "Traceback" not in response.text
    assert "model_unavailable" not in response.text
    assert "transcription_failed" not in response.text


def test_unicode_transcript_is_preserved(monkeypatch: pytest.MonkeyPatch) -> None:
    async def hindi_transcribe(_audio, language: str):
        return result(language, transcript="मेरे बेटे की पढ़ाई के लिए मदद चाहिए।")

    monkeypatch.setattr(routes, "transcribe_audio", hindi_transcribe)
    response = client.post("/api/v1/transcribe", files={"audio": ("speech.wav", wav_bytes(), "audio/wav")}, data={"language": "hi"})
    assert response.status_code == 200
    assert response.json()["transcript"] == "मेरे बेटे की पढ़ाई के लिए मदद चाहिए।"


def test_upload_is_closed_and_audio_is_not_written_to_disk(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(routes, "transcribe_audio", fake_transcribe)
    upload = UploadFile(filename="synthetic.wav", file=BytesIO(wav_bytes()))
    response = asyncio.run(routes.transcribe(audio=upload, language="auto"))
    assert response.speech_detected is True
    assert upload.file.closed
    assert list(tmp_path.iterdir()) == []


def test_model_initializes_once_and_is_reused(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = []
    fake_model = object()

    def create_model(*args, **kwargs):
        calls.append((args, kwargs))
        return fake_model

    monkeypatch.setattr(transcription, "_MODEL", None)
    monkeypatch.setattr(transcription, "WhisperModel", create_model)
    monkeypatch.setattr(config, "WHISPER_MODEL", "base")
    monkeypatch.setattr(config, "WHISPER_DEVICE", "cpu")
    monkeypatch.setattr(config, "WHISPER_COMPUTE_TYPE", "int8")
    monkeypatch.setattr(config, "WHISPER_CPU_THREADS", 4)
    assert transcription._get_model() is fake_model
    assert transcription._get_model() is fake_model
    assert len(calls) == 1
    assert calls[0][0] == ("base",)
    assert calls[0][1]["device"] == "cpu"
    assert calls[0][1]["compute_type"] == "int8"
    assert calls[0][1]["cpu_threads"] == 4


def test_concurrent_model_initialization_is_singleton(monkeypatch: pytest.MonkeyPatch) -> None:
    created = []
    fake_model = object()

    def create_model(*_args, **_kwargs):
        created.append(True)
        time.sleep(0.03)
        return fake_model

    monkeypatch.setattr(transcription, "_MODEL", None)
    monkeypatch.setattr(transcription, "WhisperModel", create_model)
    with ThreadPoolExecutor(max_workers=5) as pool:
        models = list(pool.map(lambda _index: transcription._get_model(), range(5)))
    assert all(model is fake_model for model in models)
    assert len(created) == 1


def test_model_initialization_failure_has_safe_category(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(transcription, "_MODEL", None)
    monkeypatch.setattr(transcription, "WhisperModel", Mock(side_effect=RuntimeError("private local detail")))
    with pytest.raises(transcription.TranscriptionServiceError) as error:
        transcription._get_model()
    assert error.value.kind == "model_unavailable"
    assert "private local detail" not in str(error.value)


def test_inference_failure_has_safe_category(monkeypatch: pytest.MonkeyPatch) -> None:
    class BrokenModel:
        def transcribe(self, *_args, **_kwargs):
            raise RuntimeError("synthetic transcript must not leak")

    monkeypatch.setattr(transcription, "_MODEL", BrokenModel())
    decoded = decode_audio(wav_bytes())
    with pytest.raises(transcription.TranscriptionServiceError) as error:
        transcription._transcribe_sync(decoded, "hinglish")
    assert error.value.kind == "transcription_failed"
    assert "synthetic transcript" not in str(error.value)


def test_hinglish_is_not_passed_as_unsupported_whisper_code(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = {}

    class FakeModel:
        def transcribe(self, _audio, **kwargs):
            seen.update(kwargs)
            return iter([SimpleNamespace(text="Namaste, help chahiye.")]), SimpleNamespace(
                language="hi", language_probability=0.8
            )

    monkeypatch.setattr(transcription, "_MODEL", FakeModel())
    decoded = decode_audio(wav_bytes(sample=300))
    output = transcription._transcribe_sync(decoded, "hinglish")
    assert output.transcript == "Namaste, help chahiye."
    assert output.speech_detected is True
    assert seen["language"] == "hi"
    assert output.detected_language is None and output.effective_language == "hi"
    assert "unexpected_script" not in output.review_reasons
    assert seen["task"] == "transcribe"
    assert seen["vad_filter"] is True


def test_missing_speech_does_not_claim_confidence() -> None:
    decoded = decode_audio(wav_bytes())
    assert decoded.samples.dtype.name == "float32"
    assert decoded.duration_seconds == pytest.approx(0.2, abs=0.02)
