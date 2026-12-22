"""Local, opt-in speech lab. No chat, knowledge, provider or session dependencies."""
from dataclasses import asdict
from functools import lru_cache
import json
from threading import Lock
from time import perf_counter
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
import psutil
from starlette.concurrency import run_in_threadpool

from backend import config
from backend.voice import transcription
from backend.voice.audio_validation import AudioValidationError, decode_audio
from backend.voice.roman import roman_hindi
from backend.voice.scoring import compare

_BUSY = Lock()
TYPES = {"audio/wav", "audio/x-wav", "audio/webm", "audio/ogg", "audio/mp4", "audio/x-m4a",
         "audio/mpeg", "audio/flac", "audio/x-flac", "audio/aac", "audio/mp3", "application/ogg"}
FORMATS = {"wav", "matroska", "webm", "ogg", "mov", "mp4", "m4a", "mp3", "flac", "aac"}


def guard(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if not (config.APP_ENV == "development" and config.SPEECH_TEST_ENABLED
            and request.client and request.client.host in {"127.0.0.1", "::1"}
            and request.url.hostname in {"localhost", "127.0.0.1", "::1"}
            and request.headers.get("origin") in {None, *config.CORS_ORIGINS, str(request.base_url).rstrip("/")}
            and request.headers.get("sec-fetch-site") != "cross-site"):
        raise HTTPException(404, "Unavailable")


router = APIRouter(prefix="/api/v1/speech-test", dependencies=[Depends(guard)], include_in_schema=False)


@lru_cache(maxsize=1)
def references():
    path = config.ROOT / "evaluation" / "step19_6_references.json"
    try:
        return {c["id"]: c for c in json.loads(path.read_text(encoding="utf8"))}
    except (ValueError, OSError, KeyError, TypeError):
        raise HTTPException(503, "Reference set unavailable") from None


@router.get("/references")
def prompts():
    return dict(cases=list(references().values()), seconds=config.WHISPER_MAX_AUDIO_SECONDS,
                bytes=config.WHISPER_MAX_FILE_BYTES, default=config.WHISPER_MODEL)


def audio_header(data):
    # Only self-contained media. Reject text playlists and external references before probing.
    return (data.startswith((b"RIFF", b"RF64", b"fLaC", b"OggS", b"ID3", b"\x1aE\xdf\xa3"))
            or data[4:8] == b"ftyp" or (len(data) > 1 and data[0] == 255 and data[1] >= 224))


def evaluate(payload, case, language, model):
    if not _BUSY.acquire(blocking=False):
        raise HTTPException(429, "Comparison already running")
    try:
        try:
            audio = decode_audio(payload)
        except AudioValidationError as exc:
            raise HTTPException(422, exc.kind) from None
        if not FORMATS.intersection(audio.container_format.split(",")):
            raise HTTPException(415, "Unsupported container")
        results = []
        process = psutil.Process()
        for size in (("base", "small") if model == "both" else (model,)):
            started = perf_counter()
            try:
                result = transcription._transcribe_sync(audio, language, size=size)
            except transcription.TranscriptionServiceError as exc:
                results.append(dict(model=size, error=exc.kind))
                continue
            wall = round((perf_counter()-started)*1000)
            results.append(dict(**asdict(result), wall_ms=wall, roman=roman_hindi(result.transcript),
                                process_mib=round(process.memory_info().rss / 2**20, 1),
                                **compare(case, result.transcript)))
        return dict(results=results, signal=asdict(audio.signal))
    finally:
        _BUSY.release()


@router.post("/{case_id}")
async def run_test(request: Request, case_id: str, language: Literal["en", "hi", "auto"],
                   model: Literal["base", "small", "both"]):
    case = references().get(case_id)
    if not case:
        raise HTTPException(404, "Unknown reference")
    if request.headers.get("content-type", "").split(";")[0].lower() not in TYPES:
        raise HTTPException(415, "Unsupported audio type")
    if _BUSY.locked():
        raise HTTPException(429, "Busy")
    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > config.WHISPER_MAX_FILE_BYTES:
            raise HTTPException(413, "Audio too large")
        payload.extend(chunk)
    if not audio_header(payload):
        raise HTTPException(415, "Unsupported audio header")
    return await run_in_threadpool(evaluate, bytes(payload), case, language, model)
