"""Local routing and comparison contracts without credentials, downloads or inference."""
import asyncio
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from backend.api import speech_test
from backend.voice import providers, transcription as service
from backend.voice.indic_worker import render
from backend.voice.scoring import entities


def test_ctc_collapses_adjacent_repeats_only():
    vocab = ["▁हम", "ला"]
    assert render([0, 0, 256, 0, 1, 1, 256], vocab, False) == "हम हमला"
    assert render([0, 1, 1], vocab, True) == "हमलाला"


@pytest.mark.parametrize("name", providers.INDIC_NAMES)
def test_indic_gate_and_language(monkeypatch, name):
    monkeypatch.setattr(providers.config, "INDIC_SPEECH_ENABLED", True)
    monkeypatch.setattr(providers, "installed", lambda _: True)
    monkeypatch.setattr(providers.config, "APP_ENV", "production")
    assert not providers.indic_available(name)
    monkeypatch.setattr(providers.config, "APP_ENV", "development")
    assert providers.indic_available(name)
    assert providers.inspect_clip(None, "auto", name, {})["error"] == "unsupported_language"
    monkeypatch.setattr(providers, "installed", lambda _: False)
    assert not speech_test.prompts()["indic"][name]["available"]


def test_worker_does_not_receive_credentials_or_echo_failures(monkeypatch):
    monkeypatch.setattr(providers, "indic_available", lambda _: True)
    monkeypatch.setattr(providers.psutil, "virtual_memory", lambda: SimpleNamespace(available=4*2**30))
    monkeypatch.setenv("HF_TOKEN", "private")
    monkeypatch.setenv("GROQ_API_KEY", "private")
    worker = Mock(side_effect=OSError("private"))
    monkeypatch.setattr(providers.subprocess, "run", worker)
    clip = SimpleNamespace(samples=np.zeros(512))
    assert providers.inspect_clip(clip, "hi", "indic_hi", {}) == dict(model="indic_hi", error="worker_unavailable")
    env = worker.call_args.kwargs["env"]
    assert "HF_TOKEN" not in env and not env["GROQ_API_KEY"].strip() and env["HF_HUB_OFFLINE"] == "1"


def test_all_models_use_same_clip_and_keep_failures(monkeypatch):
    audio = SimpleNamespace(container_format="wav", signal=None)
    monkeypatch.setattr(speech_test, "decode_audio", lambda _: audio)
    monkeypatch.setattr(speech_test, "asdict", lambda _: {})
    calls = []
    def inspect(clip, lang, name, case):
        assert clip is audio and lang == "hi"
        calls.append(name)
        return dict(model=name, error="model_unavailable")
    monkeypatch.setattr(speech_test, "inspect_clip", inspect)
    assert len(speech_test.evaluate(b"", {}, "hi", "hindi_all")["results"]) == 7
    assert calls == ["base", "small", "vosk_hi", *providers.INDIC_NAMES]


@pytest.mark.parametrize("language", ["hi", "hinglish"])
def test_mixed_draft_and_memory_fallback(monkeypatch, language):
    monkeypatch.setattr(service.config, "APP_ENV", "development")
    monkeypatch.setattr(service.config, "INDIC_SPEECH_ENABLED", True)
    monkeypatch.setattr(service.config, "INDIAN_SPEECH_ROUTING", True)
    result = service.TranscriptionResult("", None, "hi", 1, 10, False, "indic_multi_rnnt", None, effective_language="hi")
    primary, alternate = Mock(), Mock()
    primary.recognize.return_value = result
    alternate.recognize.return_value = replace(result, model="indic_hi")
    monkeypatch.setitem(providers.PROVIDERS, result.model, primary)
    monkeypatch.setitem(providers.PROVIDERS, "indic_hi", alternate)
    draft = asyncio.run(service.transcribe_audio(None, language))
    assert draft.requested_language == language and draft.effective_language == "hi"
    assert draft.detected_language is None and draft.language_probability is None
    alternate.recognize.assert_not_called()
    primary.recognize.side_effect = MemoryError
    draft = asyncio.run(service.transcribe_audio(None, language))
    assert draft.model == "indic_hi" and draft.requested_model == result.model and draft.fallback_reason == "low_memory"


@pytest.mark.parametrize("mode,dev", [("auto", True), ("en", True), ("hi", False), ("hinglish", False)])
def test_preserve_existing_routes(monkeypatch, mode, dev):
    monkeypatch.setattr(service.config, "APP_ENV", "development" if dev else "production")
    monkeypatch.setattr(service.config, "INDIC_SPEECH_ENABLED", True)
    monkeypatch.setattr(service.config, "INDIAN_SPEECH_ROUTING", True)
    monkeypatch.setattr(service, "_transcribe_sync", lambda audio, lang, retry: lang)
    assert asyncio.run(service.transcribe_audio(None, mode)) == mode


@pytest.mark.parametrize("text,expected", [
    ("मेरा बेटा क्लास नाइन में है", {"education_level": "Class 9"}),
    ("क्लास टेन में एटी टू पर्सेंट मार्क्स मिले", {"marks_percentage": 82, "previous_exam_level": "Class 10"}),
    ("मेरे पास इनकम सर्टिफ़िकेट नहीं है", {"doc:income certificate": "missing"}),
    ("हमारे पास मार्क शीट नहीं है लेकिन आय प्रमाण पत्र है",
     {"doc:marksheet": "missing", "doc:income certificate": "available"}),
    ("मेरी फ़ैमिली इनकम मंथली बीस हजार है", {"income_owner": "family", "income_period": "monthly", "income_amount": 20000}),
    ("मेरी स्कॉलरशिप अप्रूव कर दीजिए", {"intent": "official_approval_request"}),
])
def test_code_switched_evidence(text, expected):
    assert expected.items() <= entities(text).items()


@pytest.mark.parametrize("text", ["मेरे पास इनकम सर्टिफ़िकेट है 150000", "इनकम टैक्स 20000 है",
                                  "क्लास टेन में सेवेंटी एक परसेंट मार्क्स", "इनकम क्लास फीस 20000"])
def test_no_partial_numbers_or_document_income(text):
    assert not ({"income_amount", "marks_percentage"} & entities(text).keys())


def test_dashboard_pairs_and_privacy():
    from backend.evaluation.routes import indian_speech
    summary = indian_speech()
    for language, count in (("hi", 25), ("hinglish", 30)):
        clean = [g for g in summary.groups if g.source == "synthetic" and g.condition == "clean"
                 and g.mode == "hi" and g.language == language]
        assert len(clean) == 7 and {g.model for g in clean} == set(providers.PROVIDERS)
        assert all(g.count == count and g.rates["failure"][:2] == (0, count) for g in clean)
    assert not any(g.language == "en" and g.model.startswith("indic") for g in summary.groups)
    assert all(k not in summary.model_dump_json() for k in ('"transcript"', '"pcm"', '"fingerprints"'))
