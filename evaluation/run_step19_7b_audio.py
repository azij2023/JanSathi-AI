"""Bounded offline trials on predefined public or synthetic fixtures only."""
from dataclasses import asdict
from hashlib import sha256
import json
import os
import sys
from threading import Timer
from time import perf_counter

import numpy as np
import psutil
from prepare_step19_6 import CACHE, ROOT

sys.path.insert(0, str(ROOT.parent))
CASES = dict(zip("ABCDEFGH", ["hi01","hi02","hi20","hi03","b_hi1","hinglish05","b_hinglish1","en02"]))


def references():
    data = []
    for file in [ROOT/"step19_6_references.json", ROOT/"step19_7b_references.json",
                 CACHE/"hi_in.json", CACHE/"en_us.json"]:
        data.extend(json.loads(file.read_text(encoding="utf8")))
    refs = {r["id"]:r for r in data}
    parts = data[:4]
    refs["paragraph"] = dict(language="hi", split="development",
        reference=" ".join(r["reference"] for r in parts),
        expected={k:v for r in parts for k,v in r["expected"].items()})
    return refs


def sample(key, effect):
    from backend.voice.audio_validation import decode_audio
    from evaluation.run_step19_5_audio import wav
    if key == "paragraph":
        return decode_audio(wav(np.concatenate([np.pad(sample("hi0"+str(i),"clean").samples,
                                                        (0,2000)) for i in range(1,5)])))
    audio = decode_audio((CACHE/(key+".wav")).read_bytes())
    if effect in ("noisy","filtered"):
        x = audio.samples
        noise = np.random.default_rng(197).normal(size=x.size)*np.sqrt(np.mean(x*x)/10)
        x = x+noise
        if effect == "filtered":
            # Simple noise attenuation probe, with the same added noise as the control.
            x = np.convolve(x,[.25,.5,.25],mode="same")
        audio = decode_audio(wav(x))
    return audio


def jobs(refs, threads):
    if threads == 2:
        for key in ("hi01","hinglish05","en02"):
            yield key,"clean","en" if key=="en02" else "hi"
        return
    for key in dict.fromkeys([*CASES.values(),"paragraph",*refs]):
        lang = refs[key]["language"]
        if key.startswith("b_") or key in CASES.values() or key=="paragraph":
            yield key,"clean","en" if lang=="en" else "hi"
            if lang=="hinglish" and key.startswith("b_"):
                for mode in ("en","auto"):
                    yield key,"clean",mode
    for key in ("hi01","hinglish05","en02"):
        for effect in ("noisy","filtered"):
            yield key,effect,"en" if key=="en02" else "hi"


def main(model, threads):
    assert model in {"base","small"} and threads in (2,4)
    os.environ.update(HF_HUB_OFFLINE="1", GROQ_API_KEY=" ", WHISPER_MODEL=model,
                      WHISPER_CPU_THREADS=str(threads), WHISPER_FALLBACK_BASE="false")
    from backend.voice import transcription as service
    proc = psutil.Process()
    path = CACHE/f"b_{model}_{threads}.jsonl"
    done = {}
    if path.exists():
        for line in path.read_text(encoding="utf8").splitlines():
            r = json.loads(line)
            done[r["id"],r["condition"],r["mode"]] = r["pcm"]
    refs = references()
    with path.open("a", encoding="utf8") as out:
        for key,effect,mode in jobs(refs,threads):
            start = perf_counter()
            audio = sample(key,effect)
            prep = round(1000*(perf_counter()-start),2)
            digest = sha256(audio.samples.tobytes()).hexdigest()
            if (key,effect,mode) in done:
                assert done[key,effect,mode] == digest
                continue
            cold = service.model_initialization_ms() is None
            row = dict(id=key,condition=effect,mode=mode,model=model,threads=threads,pcm=digest,
                       cold=cold,prep_ms=prep,audio_duration_seconds=audio.duration_seconds,
                       transcript="",review_reasons=["empty"],processing_time_ms=None)
            def save():
                out.write(json.dumps(row,ensure_ascii=False)+"\n")
                out.flush()
            def timeout():
                row.update(error="timeout")
                save()
                os._exit(124)
            timer = Timer(75,timeout)
            start = perf_counter()
            proc.cpu_percent()
            timer.start()
            try:
                if psutil.virtual_memory().available < (1250 if cold and model=="small" else 500)*2**20:
                    raise MemoryError
                result = service._transcribe_sync(audio,mode,size=model)
                assert result.model == model
                row.update(asdict(result))
            except (MemoryError, service.TranscriptionServiceError) as e:
                row["error"] = getattr(e,"kind","memory")
            finally:
                timer.cancel()
                timer.join()
            memory = proc.memory_info()
            row.update(wall_ms=round((perf_counter()-start)*1000,2),cpu=proc.cpu_percent()/psutil.cpu_count(),
                       initialization_ms=service.model_initialization_ms(),
                       peak_mib=round(getattr(memory,"peak_wset",memory.rss)/2**20,2))
            save()
            print(model,key,effect,mode,row.get("error",row["processing_time_ms"]),flush=True)
            if row.get("error"):
                break


if __name__ == "__main__":
    main(sys.argv[1],int(sys.argv[2]))
