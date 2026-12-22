"""Local adapter contracts. No models, real audio or external calls."""
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from backend.voice import providers as p
from backend.voice.transcription import TranscriptionResult, TranscriptionServiceError
from backend.api import speech_test
from backend.evaluation.routes import SpeechSummary
from backend.evaluation.benchmarks import artifact


@pytest.mark.parametrize("name", ["indic_hi","indic_multi","unrecognized"])
def test_unavailable_never_substitutes(name):
    assert p.inspect_clip(None,"hi",name,{}) == dict(model=name,error="model_unavailable")


def test_unsupported_language():
    with pytest.raises(TranscriptionServiceError,match="unsupported_language"):
        p.Whisper("base").recognize(None,"fr")


@pytest.mark.parametrize("error,kind", [(MemoryError,"low_memory"),(TimeoutError,"timeout"),
                                         (ImportError,"dependency_missing")])
def test_failure(monkeypatch,error,kind):
    provider = Mock()
    provider.recognize.side_effect = error("private")
    monkeypatch.setitem(p.PROVIDERS,"base",provider)
    assert p.inspect_clip(None,"hi","base",{}) == dict(model="base",error=kind)


def test_low_memory_preflight(monkeypatch):
    monkeypatch.setattr(p.psutil,"virtual_memory",lambda:SimpleNamespace(available=1))
    assert p.inspect_clip(None,"en","base",{})["error"]=="low_memory"


def test_unconfirmed_facts(monkeypatch):
    provider = Mock()
    provider.recognize.return_value = TranscriptionResult(
        "Our annual family income is $1,50,000 rupees.",None,"en",2,400,True,"base",None)
    monkeypatch.setitem(p.PROVIDERS,"base",provider)
    case = speech_test.references()["en02"]
    result = p.inspect_clip(SimpleNamespace(signal=SimpleNamespace(preprocessing_ms=5)),"en","base",case)
    assert result["candidate"] == 150000 and result["currency"] == "conflict"
    assert result["clarification_required"] and "income_amount" in result["missing"]
    assert result["language_probability"] is None and result["total_ms"] >= 5


def test_comparison():
    a = dict(extracted={"income_amount":0,"marks_percentage":75})
    b = dict(extracted={"marks_percentage":78})
    assert p.differences([a,b]) == ["income_amount","marks_percentage"]
    assert not p.differences([a,a])
    assert not p.differences([b,dict(error="timeout")])


def test_new_prompts():
    rows = speech_test.extra_prompts()
    assert len(rows)==20 and not rows.keys() & speech_test.references().keys()
    assert all(r["roman"].isascii() and r["expected"] for r in rows.values())


def test_published_pairs():
    result = SpeechSummary.model_validate(artifact("step19_7b_results"))
    groups = [g for g in result.groups if g.condition=="clean" and g.source=="all"]
    assert len(groups)==10 and all(g.count==30 for g in groups)
    assert all("failure" in g.rates for g in groups)
    assert "transcript" not in result.model_dump_json().replace("empty_transcript","")


def test_vosk_language_and_development_gate(monkeypatch):
    monkeypatch.setattr(p.config,"APP_ENV","production")
    monkeypatch.setattr(p.config,"VOSK_HINDI_LAB",True)
    assert not p.vosk_available()
    assert p.inspect_clip(None,"hi","vosk_hi",{})["error"] == "model_unavailable"
    assert p.inspect_clip(None,"auto","vosk_hi",{})["error"] == "unsupported_language"


def test_vosk_timeout(monkeypatch):
    monkeypatch.setattr(p,"vosk_available",lambda:True)
    monkeypatch.setattr(p.subprocess,"run",Mock(side_effect=p.subprocess.TimeoutExpired("worker",40)))
    clip = SimpleNamespace(samples=Mock())
    assert p.inspect_clip(clip,"hi","vosk_hi",{})["error"] == "timeout"


def test_three_way_disagreement():
    a = dict(extracted={"doc:income certificate":"available"})
    b = dict(extracted={"doc:income certificate":"missing"})
    assert p.differences([a,a,b]) == ["doc:income certificate"]
