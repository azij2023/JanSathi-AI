"""Offline inference on the fixed corpus. Run one model per process."""
import argparse
from dataclasses import asdict
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import psutil

from prepare_step19_6 import CACHE, ROOT

sys.path.insert(0, str(ROOT.parent))


def variants(x):
    yield "quiet", x * .02
    rng = np.random.default_rng(196)
    noise = rng.normal(size=len(x)) * np.sqrt(np.mean(x*x))
    for db in [20, 10]:
        yield f"noise{db}", x + noise * 10**(-db/20)
    for speed in [1.15, .85]:
        yield ("fast" if speed > 1 else "slow"), np.interp(np.arange(0, len(x), speed), np.arange(len(x)), x)
    yield "leading", np.pad(x, (16000, 0))
    yield "trailing", np.pad(x, (0, 16000))


def corpus():
    from backend.voice.audio_validation import decode_audio
    from evaluation.run_step19_5_audio import wav

    cases = json.loads((ROOT / "step19_6_references.json").read_text(encoding="utf8"))
    for lang in ("hi_in", "en_us"):
        cases.extend(json.loads((CACHE / (lang + ".json")).read_text(encoding="utf8")))
    for case in cases:
        key, lang = case["id"], case["language"]
        sample = decode_audio((CACHE / (key + ".wav")).read_bytes())
        modes = {"hi": ["hi", "auto"], "en": ["en", "auto"], "hinglish": ["hi", "auto", "en"]}[lang]
        for mode in modes:
            yield key, "clean", mode, sample
        if key in {"hi01", "en01", "hinglish01"}:
            yield key, "repeat_timing", modes[0], sample
        if key in {"hi02", "hinglish03", "en03", "hi17", "hinglish19", "en18"}:
            for effect, pcm in variants(sample.samples):
                yield key, effect, modes[0], decode_audio(wav(pcm))
        if key == "hi09":
            yield key, "repeated", "hi", decode_audio(wav(np.tile(np.pad(sample.samples, (0, 1600)), 5)))
    for name, pcm in [("silence", np.zeros(32000)), ("noise", np.random.default_rng(196).normal(0, .05, 32000))]:
        yield name, "control", "auto", decode_audio(wav(pcm))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=["base", "small"])
    parser.add_argument("--experiment", action="store_true")
    args = parser.parse_args()
    os.environ.update(GROQ_API_KEY=" ", HF_HUB_OFFLINE="1", WHISPER_MODEL=args.model,
                      WHISPER_CPU_THREADS="4", WHISPER_FALLBACK_BASE="false", WHISPER_MAX_CONCURRENT="1")
    from backend.voice import transcription as service
    from evaluation.run_step19_5_audio import experiment, PROFILES, wav
    from backend.voice.audio_validation import decode_audio
    PROFILES.update(recheck={}, script={"initial_prompt": "हिंदी भाषा।", "temperature": 0.0, "no_repeat_ngram_size": 6},
                    penalty={"repetition_penalty": 1.1}, context={"condition_on_previous_text": True},
                    gain={}, short_vad={"vad_parameters": {"min_speech_duration_ms": 0, "speech_pad_ms": 400}})
    from contextlib import nullcontext

    proc = psutil.Process()
    path = CACHE / (args.model + ("_options" if args.experiment else "") + ".jsonl")
    done = {}
    if path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            old = json.loads(line)
            done[tuple(old[k] for k in ("id", "condition", "mode", "profile"))] = old["pcm"]
    with path.open("a", encoding="utf8") as out:
        for key, condition, mode, audio in corpus():
            profiles = ["baseline"]
            if args.experiment:
                profiles = []
                if condition == "repeat_timing":
                    profiles.append("recheck")
                if condition == "clean" and mode == "hi":
                    profiles.append("script")
                if condition == "control":
                    mode = "hi"
                    profiles.extend(["script", "repeat_guard"])
                if condition == "clean" and mode != "auto" and not (key.startswith("hinglish") and mode == "en"):
                    if key in {"hi01", "hi09", "hinglish03", "en02", "hi17", "hinglish19", "en18"}:
                        profiles.extend(["greedy", "repeat_guard", "padding", "sensitive_vad",
                                         "vocabulary", "bilingual", "penalty", "context", "short_vad"])
                if condition == "quiet":
                    # Bounded test-only gain. Do not promote this without evidence on real noise.
                    audio = decode_audio(wav(audio.samples * min(4, .92 / max(.001, audio.signal.peak))))
                    profiles.append("gain")
            for profile in profiles:
                existing = done.get((key, condition, mode, profile))
                if existing:
                    if existing != sha256(audio.samples.tobytes()).hexdigest():
                        raise SystemExit("Audio changed. Use a fresh evaluation cache for both runs.")
                    continue
                cold = service.model_initialization_ms() is None
                start = perf_counter()
                with experiment(profile, mode) if args.experiment else nullcontext():
                    result = service._transcribe_sync(audio, mode)
                wall = round(1000*(perf_counter()-start), 2)
                assert result.model == args.model
                memory = proc.memory_info()
                row = dict(id=key, mode=mode, condition=condition, profile=profile, **asdict(result),
                           pcm=sha256(audio.samples.tobytes()).hexdigest(), cold=cold, wall_ms=wall,
                           initialization_ms=service.model_initialization_ms(),
                           peak_mib=round(getattr(memory, "peak_wset", memory.rss)/2**20, 2))
                out.write(json.dumps(row, ensure_ascii=False) + "\n")
                out.flush()
                print(key, condition, mode, result.processing_time_ms, row["peak_mib"], flush=True)


if __name__ == "__main__":
    main()
