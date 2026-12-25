"""Lazy, bounded, local Faster-Whisper transcription service."""

from __future__ import annotations

from contextlib import nullcontext
from dataclasses import dataclass, replace
import gc
import logging
from threading import BoundedSemaphore, Lock, RLock
from time import perf_counter

from faster_whisper import WhisperModel
from starlette.concurrency import run_in_threadpool

from backend import config
from backend.voice.audio_validation import DecodedAudio
from backend.voice.quality import Issue, Script, Outcome, assess_output, signal_status

logger = logging.getLogger("jansathi.voice")
_MODEL: WhisperModel | None = None
_MODEL_LOCK = Lock()
# Only the development comparator switches sizes. Hold across initialization and decoding.
_COMPARISON_LOCK = RLock()
_LOAD_COUNT = 0
_TARGET: str | None = None
_EFFECTIVE: str | None = None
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
    requested_model: str | None = None
    hindi_retry_model: str | None = None
    initialization_ms: int | None = None
    fallback_reason: str | None = None


def small_retry_enabled():
    return (config.APP_ENV == "development" and config.WHISPER_MODEL == "base"
            and config.WHISPER_SMALL_HINDI_RETRY)


def _get_model(size: str | None = None, *, manual_retry: bool = False) -> WhisperModel:
    """One active model. Development comparisons never substitute a different size."""
    global _MODEL, _LOAD_COUNT, _TARGET, _EFFECTIVE, _MODEL_INITIALIZATION_MS
    requested = size or config.WHISPER_MODEL
    if size is not None and size not in {"base", "small"}:
        raise TranscriptionServiceError("invalid")
    fallback = (size is None or manual_retry) and requested == "small" and config.WHISPER_FALLBACK_BASE
    with _MODEL_LOCK:
        if _MODEL is not None and (_TARGET is None or
                                   (_TARGET == requested and (_EFFECTIVE == requested or fallback))):
            return _MODEL
        if _MODEL is not None:
            _MODEL = None
            gc.collect()
        _TARGET = _EFFECTIVE = _MODEL_INITIALIZATION_MS = None
        started = perf_counter()
        for choice in ([requested, "base"] if fallback else [requested]):
            try:
                _MODEL = WhisperModel(
                    choice, device=config.WHISPER_DEVICE, compute_type=config.WHISPER_COMPUTE_TYPE,
                    cpu_threads=config.WHISPER_CPU_THREADS, num_workers=1,
                    local_files_only=size is not None or choice != requested,
                )
            except Exception:
                logger.warning("Speech model unavailable size=%s", choice)
                continue
            _LOAD_COUNT += 1
            _TARGET, _EFFECTIVE = requested, choice
            _MODEL_INITIALIZATION_MS = round((perf_counter() - started) * 1000)
            logger.info("Speech model requested=%s effective=%s initialization_ms=%d",
                        requested, choice, _MODEL_INITIALIZATION_MS)
            return _MODEL
        raise TranscriptionServiceError("model_unavailable")


def model_initialization_ms() -> int | None:
    """Return local initialization duration only; no model or environment secrets."""

    return _MODEL_INITIALIZATION_MS


def _transcribe_sync(audio: DecodedAudio, requested_language: str, hindi_retry: bool = False,
                     *, size: str | None = None) -> TranscriptionResult:
    if requested_language not in {"en", "hi", "auto", "hinglish"} or (hindi_retry and requested_language != "hi"):
        raise TranscriptionServiceError("invalid")
    use_small = small_retry_enabled()
    alternate = hindi_retry and use_small and size is None
    lock = _COMPARISON_LOCK if config.SPEECH_TEST_ENABLED or config.INDIAN_SPEECH_ROUTING or use_small or size else nullcontext()
    with lock, _INFERENCE_SLOTS:
        previous = _LOAD_COUNT
        if alternate:
            model = _get_model("small", manual_retry=True)
        else:
            model = _get_model(size) if size else _get_model()
        language_hint = {"hinglish": "hi", "hi": "hi", "en": "en"}.get(requested_language)
        # A different model uses its measured Hindi baseline. A same-model retry
        # changes decoding only. Never pass reference text or expected values.
        retry_options = {}
        if hindi_retry and not (alternate and _EFFECTIVE == "small"):
            retry_options = dict(temperature=0.0, no_repeat_ngram_size=6)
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
        script, reasons = assess_output(transcript, "hinglish" if requested_language == "hinglish" else effective, probability, segments)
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
            model=_EFFECTIVE or size or config.WHISPER_MODEL,
            initialization_ms=0 if previous == _LOAD_COUNT else _MODEL_INITIALIZATION_MS,
            fallback_reason="small_initialization_failed" if _TARGET == "small" and _EFFECTIVE == "base" else None,
            requested_model="small" if alternate else size or config.WHISPER_MODEL,
            hindi_retry_model="small" if use_small else None,
            language_probability=float(probability) if probability is not None else None,
        )


def _indian_draft(audio: DecodedAudio, language: str) -> TranscriptionResult:
    """Prefer the measured Hindi head. Fall back only on service failures, never on content."""
    from .providers import PROVIDERS

    preferred = "indic_multi_rnnt"
    reason = None
    for name in (preferred, "indic_hi"):
        try:
            result = PROVIDERS[name].recognize(audio, "hi")
            reasons = result.review_reasons
            if language == "hinglish" and result.output_script == "Latin":
                reasons = tuple(r for r in reasons if r != "unexpected_script")
            return replace(result, requested_language=language, requested_model=preferred,
                           review_reasons=reasons, fallback_reason=reason,
                           hindi_retry_model="small" if small_retry_enabled() else None)
        except TimeoutError:
            raise TranscriptionServiceError("timeout") from None
        except (MemoryError, TranscriptionServiceError) as exc:
            reason = reason or getattr(exc, "kind", "low_memory")
            if reason == "worker_unavailable":
                break
    fallback = _transcribe_sync(audio, language)
    return replace(fallback, requested_model=preferred, fallback_reason=reason)


async def transcribe_audio(audio: DecodedAudio, requested_language: str, hindi_retry: bool = False) -> TranscriptionResult:
    """Run CPU-bound local decoding/transcription away from the event loop."""

    if (not hindi_retry and requested_language in {"hi", "hinglish"} and config.APP_ENV == "development"
            and config.INDIAN_SPEECH_ROUTING and config.INDIC_SPEECH_ENABLED):
        return await run_in_threadpool(_indian_draft, audio, requested_language)
    return await run_in_threadpool(_transcribe_sync, audio, requested_language, hindi_retry)
