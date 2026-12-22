"""Bounded in-memory audio decoding and validation using the installed PyAV codecs."""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from time import perf_counter

import av
import numpy as np

from backend import config


@dataclass(frozen=True)
class Signal:
    container: str
    source_rate: int
    source_channels: int
    duration: float
    peak: float
    rms: float
    silence_ratio: float
    clipping_ratio: float
    preprocessing_ms: float


def measure(samples, container, rate, channels, started):
    # Fraction of 20 ms frames below -60 dBFS RMS. This measures quiet, not speech.
    pcm = np.absolute(samples)
    square = np.square(pcm)
    windows = np.pad(square, (0, -pcm.size % 320)).reshape(-1, 320)
    return Signal(container, rate, channels, round(samples.size / 16000, 3),
                  round(float(pcm.max()), 7), round(float(np.sqrt(square.mean())), 7),
                  round(float((windows.mean(axis=1) < 1e-6).mean()), 4),
                  round(float((pcm >= 0.999).mean()), 5), round((perf_counter() - started) * 1000, 3))


@dataclass(frozen=True)
class DecodedAudio:
    samples: np.ndarray
    duration_seconds: float
    container_format: str
    signal: Signal | None = None


class AudioValidationError(Exception):
    """Safe audio-validation category; never includes uploaded data."""

    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


def decode_audio(data: bytes, *, max_duration_seconds: float | None = None) -> DecodedAudio:
    """Decode real audio frames, resample to mono 16 kHz, and enforce duration while decoding."""

    started = perf_counter()
    if not data:
        raise AudioValidationError("empty")
    duration_limit = max_duration_seconds or config.WHISPER_MAX_AUDIO_SECONDS
    try:
        container = av.open(BytesIO(data), mode="r")
    except (av.error.FFmpegError, ValueError, EOFError):
        raise AudioValidationError("invalid") from None

    with container:
        audio_streams = [stream for stream in container.streams if stream.type == "audio"]
        if not audio_streams:
            raise AudioValidationError("unsupported")
        stream = audio_streams[0]
        resampler = av.AudioResampler(format="s16", layout="mono", rate=16_000)
        output_frames: list[np.ndarray] = []
        duration = 0.0
        rate = channels = 0
        try:
            for frame in container.decode(stream):
                rate = frame.sample_rate or stream.rate or 16_000
                channels = len(frame.layout.channels)
                duration += frame.samples / rate
                if duration > duration_limit + 1e-8:
                    raise AudioValidationError("too_long")
                for output_frame in resampler.resample(frame):
                    output_frames.append(output_frame.to_ndarray().reshape(-1).copy())
            for output_frame in resampler.resample(None):
                output_frames.append(output_frame.to_ndarray().reshape(-1).copy())
        except AudioValidationError:
            raise
        except (av.error.FFmpegError, ValueError, EOFError, OSError):
            raise AudioValidationError("invalid") from None
        format_name = container.format.name or "unknown"

    if not output_frames:
        raise AudioValidationError("empty")
    pcm = np.concatenate(output_frames)
    if pcm.size == 0:
        raise AudioValidationError("empty")
    if pcm.size > duration_limit * 16000:
        raise AudioValidationError("too_long")
    samples = pcm.astype(np.float32) / 32768.0
    return DecodedAudio(
        samples=samples,
        duration_seconds=round(float(samples.size) / 16_000, 3),
        container_format=format_name,
        signal=measure(samples, format_name, rate, channels, started),
    )
