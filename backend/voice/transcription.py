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


def _transcribe_sync(audio: DecodedAudio, requested_language: str) -> TranscriptionResult:
    with _INFERENCE_SLOTS:
        model = _get_model()
        language_hint = requested_language if requested_language in {"hi", "en"} else None
        started = perf_counter()
        try:
            segments, info = model.transcribe(
                audio.samples,
                language=language_hint,
                task="transcribe",
                vad_filter=True,
                beam_size=5,
            )
            # Faster-Whisper starts work while its segment generator is consumed.
            transcript = "".join(segment.text for segment in segments).strip()
        except Exception:
            logger.error("Faster-Whisper transcription failed")
            raise TranscriptionServiceError("transcription_failed") from None
        probability = getattr(info, "language_probability", None)
        return TranscriptionResult(
            transcript=transcript,
            detected_language=getattr(info, "language", None),
            requested_language=requested_language,
            audio_duration_seconds=audio.duration_seconds,
            processing_time_ms=round((perf_counter() - started) * 1000),
            speech_detected=bool(transcript),
            model=config.WHISPER_MODEL,
            language_probability=float(probability) if probability is not None else None,
        )


async def transcribe_audio(audio: DecodedAudio, requested_language: str) -> TranscriptionResult:
    """Run CPU-bound local decoding/transcription away from the event loop."""

    return await run_in_threadpool(_transcribe_sync, audio, requested_language)
