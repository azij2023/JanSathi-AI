"""Lazy, bounded, local Faster-Whisper transcription service."""

from __future__ import annotations

from dataclasses import dataclass
import logging
from threading import BoundedSemaphore, Lock
from time import perf_counter

from faster_whisper import WhisperModel
from starlette.concurrency import run_in_threadpool

from backend import config
from backend.voice.audio_validation import DecodedAudio
from backend.voice.quality import Issue, Script, Outcome, assess_output, signal_status

logger = logging.getLogger("jansathi.voice")
_MODEL: WhisperModel | None = None
_MODEL_LOCK = Lock()
_INFERENCE_SLOTS = BoundedSemaphore(config.WHISPER_MAX_CONCURRENT)
_MODEL_INITIALIZATION_MS: int | None = None


class TranscriptionServiceError(Exception):
    """Safe category for model and inference failures."""

    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


@dataclass(frozen=True)
class TranscriptionResult:
    transcript: str
    detected_language: str | None
    requested_language: str
    audio_duration_seconds: float
    processing_time_ms: int
    speech_detected: bool
    model: str
    language_probability: float | None
    effective_language: str | None = None
    output_script: Script = "none"
    review_reasons: tuple[Issue, ...] = ()
    hindi_retry: bool = False
    retained_seconds: float | None = None
    outcome: Outcome = "transcribed"
    signal_warnings: tuple[Issue, ...] = ()


def _get_model() -> WhisperModel:
    """Initialize exactly once per process; callers synchronize through a single lock."""

    global _MODEL, _MODEL_INITIALIZATION_MS
    if _MODEL is not None:
        return _MODEL
    with _MODEL_LOCK:
        if _MODEL is not None:
            return _MODEL
        started = perf_counter()
        try:
            model = WhisperModel(
                config.WHISPER_MODEL,
                device=config.WHISPER_DEVICE,
                compute_type=config.WHISPER_COMPUTE_TYPE,
                cpu_threads=config.WHISPER_CPU_THREADS,
                num_workers=1,
            )
        except Exception:
            logger.error("Faster-Whisper model initialization failed")
            raise TranscriptionServiceError("model_unavailable") from None
        _MODEL = model
        _MODEL_INITIALIZATION_MS = round((perf_counter() - started) * 1000)
        logger.info(
            "Faster-Whisper initialized model=%s device=%s compute_type=%s cpu_threads=%d initialization_ms=%d",
            config.WHISPER_MODEL,
            config.WHISPER_DEVICE,
            config.WHISPER_COMPUTE_TYPE,
            config.WHISPER_CPU_THREADS,
            _MODEL_INITIALIZATION_MS,
        )
        return _MODEL


def model_initialization_ms() -> int | None:
    """Return local initialization duration only; no model or environment secrets."""

    return _MODEL_INITIALIZATION_MS


def _transcribe_sync(audio: DecodedAudio, requested_language: str, hindi_retry: bool = False) -> TranscriptionResult:
    if requested_language not in {"en", "hi", "auto", "hinglish"} or (hindi_retry and requested_language != "hi"):
        raise TranscriptionServiceError("invalid")
    with _INFERENCE_SLOTS:
        model = _get_model()
        language_hint = requested_language if requested_language in {"hi", "en"} else None
        # A one-off user-requested retry uses a different decode, without a text prompt.
        retry_options = dict(temperature=0.0, no_repeat_ngram_size=6) if hindi_retry else {}
        started = perf_counter()
        try:
            segments, info = model.transcribe(
                audio.samples,
                language=language_hint,
                task="transcribe",
                vad_filter=True,
                beam_size=5,
                condition_on_previous_text=False,
                **retry_options,
            )
            # Faster-Whisper starts work while its segment generator is consumed.
            effective = info.language
            if language_hint and effective != language_hint:
                raise ValueError("Decoder changed the requested language")
            segments = list(segments)
            retained = getattr(info, "duration_after_vad", None)
            transcript = "".join(segment.text for segment in segments).strip()
            if retained == 0 or (retained is not None and audio.signal and audio.signal.peak == 0):
                transcript = ""
        except Exception:
            logger.error("Faster-Whisper transcription failed")
            raise TranscriptionServiceError("transcription_failed") from None
        # Forced decoding returns the supplied code and 1.0 without language detection.
        detected = effective if language_hint is None and transcript else None
        probability = getattr(info, "language_probability", None) if detected else None
        script, reasons = assess_output(transcript, effective, probability, segments)
        outcome, warnings = signal_status(audio.signal, retained, transcript)
        return TranscriptionResult(
            transcript=transcript,
            detected_language=detected,
            effective_language=language_hint or detected,
            output_script=script,
            review_reasons=reasons,
            signal_warnings=warnings,
            retained_seconds=retained,
            outcome=outcome,
            hindi_retry=hindi_retry,
            requested_language=requested_language,
            audio_duration_seconds=audio.duration_seconds,
            processing_time_ms=round((perf_counter() - started) * 1000),
            speech_detected=bool(transcript),
            model=config.WHISPER_MODEL,
            language_probability=float(probability) if probability is not None else None,
        )


async def transcribe_audio(audio: DecodedAudio, requested_language: str, hindi_retry: bool = False) -> TranscriptionResult:
    """Run CPU-bound local decoding/transcription away from the event loop."""

    return await run_in_threadpool(_transcribe_sync, audio, requested_language, hindi_retry)
