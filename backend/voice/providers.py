"""Development comparison registry. Never load remote code or accept model paths."""
from dataclasses import asdict, dataclass, replace
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter
from backend import config
from typing import Protocol

import psutil

from . import transcription
from .indic_assets import installed
from .audio_validation import DecodedAudio
from .roman import roman_hindi
from .scoring import compare


class Provider(Protocol):
    def recognize(self, audio: DecodedAudio, language: str) -> transcription.TranscriptionResult: ...


@dataclass(frozen=True)
class Whisper:
    size: str

    def recognize(self, audio, language):
        if language not in {"en", "hi", "auto"}:
            raise transcription.TranscriptionServiceError("unsupported_language")
        return transcription._transcribe_sync(audio, language, size=self.size)


INDIC_NAMES = {
    "indic_hi": "IndicConformer Hindi · CTC",
    "indic_hi_rnnt": "IndicConformer Hindi · RNN-T",
    "indic_multi": "IndicConformer 600M · CTC",
    "indic_multi_rnnt": "IndicConformer 600M · RNN-T",
}


def indic_available(name):
    return (config.APP_ENV == "development" and config.INDIC_SPEECH_ENABLED and name in INDIC_NAMES
            and installed(name.removesuffix("_rnnt")))


def vosk_available():
    root = Path.home()/".cache"/"jansathi-speech"/"vosk-b"
    return (config.APP_ENV == "development" and config.SPEECH_TEST_ENABLED and config.VOSK_HINDI_LAB
            and sys.platform == "win32" and (root/"lib/vosk/libvosk.dll").is_file()
            and (root/"vosk-model-small-hi-0.22/am/final.mdl").is_file())


class LocalHindi:
    """Short-lived decoder with no shared native library or on-disk audio."""
    def __init__(self, name="vosk_hi"):
        self.name = name
        self.worker_mib = None

    def recognize(self, audio, language):
        if language != "hi":
            raise transcription.TranscriptionServiceError("unsupported_language")
        vosk = self.name == "vosk_hi"
        if not (vosk_available() if vosk else indic_available(self.name)):
            raise transcription.TranscriptionServiceError("model_unavailable")
        with transcription._COMPARISON_LOCK, transcription._INFERENCE_SLOTS:
            # Release the previous Whisper size before starting a separate runtime.
            with transcription._MODEL_LOCK:
                transcription._MODEL = None
                transcription._TARGET = transcription._EFFECTIVE = None
                transcription._MODEL_INITIALIZATION_MS = None
            minimum = 512 if vosk else (1800 if self.name.startswith("indic_multi") else 950)
            if psutil.virtual_memory().available < minimum * 2**20:
                raise MemoryError
            worker = "vosk_worker.py" if vosk else "indic_worker.py"
            env = {k: v for k, v in os.environ.items() if k.upper() in {
                "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATH", "HOME", "USERPROFILE", "LOCALAPPDATA", "APPDATA"}}
            env.update(HF_HUB_OFFLINE="1", GROQ_API_KEY=" ")
            try:
                run = subprocess.run([sys.executable, "-I", str(Path(__file__).with_name(worker)), self.name],
                    input=audio.samples.astype("<f4", copy=False).tobytes(), capture_output=True, env=env,
                    timeout=40 if vosk else 60, check=True, creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
                data = json.loads(run.stdout)
                self.worker_mib = data.pop("worker_mib")
                result = transcription.TranscriptionResult(**data)
                outcome, warnings = transcription.signal_status(audio.signal, None, result.transcript)
                return replace(result, outcome=outcome, signal_warnings=warnings)
            except subprocess.TimeoutExpired:
                raise TimeoutError from None
            except (OSError, subprocess.CalledProcessError, ValueError, KeyError, TypeError):
                raise transcription.TranscriptionServiceError("worker_unavailable") from None


PROVIDERS: dict[str, Provider] = {
    "base": Whisper("base"), "small": Whisper("small"), "vosk_hi": LocalHindi(),
    **{name: LocalHindi(name) for name in INDIC_NAMES},
}


def differences(rows):
    facts = [r["extracted"] for r in rows if "extracted" in r]
    if len(facts) < 2:
        return []
    keys = set().union(*facts)
    return sorted(k for k in keys if any(row.get(k) != facts[0].get(k) for row in facts[1:]))


def inspect_clip(audio, language, size, case):
    started = perf_counter()
    try:
        if size not in PROVIDERS:
            raise transcription.TranscriptionServiceError("model_unavailable")
        if psutil.virtual_memory().available < 512 * 2**20:
            raise MemoryError
        result = PROVIDERS[size].recognize(audio, language)
    except transcription.TranscriptionServiceError as exc:
        return dict(model=size, error=exc.kind)
    except MemoryError:
        return dict(model=size, error="low_memory")
    except ImportError:
        return dict(model=size, error="dependency_missing")
    except TimeoutError:
        return dict(model=size, error="timeout")
    wall = round((perf_counter()-started)*1000)
    scored = compare(case, result.transcript)
    actual, expected = scored["extracted"], case["expected"]
    prep = audio.signal.preprocessing_ms
    return dict(**asdict(result), wall_ms=wall, roman=roman_hindi(result.transcript),
                process_mib=getattr(PROVIDERS[size], "worker_mib", None) or round(psutil.Process().memory_info().rss / 2**20, 1),
                preprocessing_ms=prep, total_ms=round(prep+wall, 2),
                correct=sorted(k for k in actual if actual[k] == expected.get(k)),
                missing=sorted(expected.keys()-actual.keys()),
                incorrect=sorted(k for k in actual if actual[k] != expected.get(k)),
                clarification_required=bool(result.review_reasons or result.signal_warnings or
                                             scored["mismatches"] or scored["income_status"] not in {"absent","valid"}),
                **scored)
