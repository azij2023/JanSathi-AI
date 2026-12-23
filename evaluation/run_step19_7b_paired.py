"""Fresh CPU runs. Only benchmark fixtures enter the private, resumable decode cache."""
from dataclasses import asdict
import json
import os
import sys
from time import perf_counter
from statistics import median
from threading import Timer

os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", HF_HUB_OFFLINE="1",
                  GROQ_API_KEY=" ", WHISPER_CPU_THREADS="4")
import psutil
from run_step19_7b_audio import CACHE, ROOT, CASES, references, sample, sha256
from score_step19_7b import summarize
from backend.voice.scoring import compare

MODELS = ("base", "small", "vosk_hi", "indic_hi", "indic_hi_rnnt", "indic_multi", "indic_multi_rnnt")


def engine(name):
    if name in {"base", "small"}:
        from backend.voice.providers import Whisper
        from backend.voice.transcription import _get_model
        _get_model(name)
        return Whisper(name)
    if name == "vosk_hi":
        from backend.voice.vosk_worker import Hindi
        return Hindi()
    from backend.voice.indic_worker import Indic
    return Indic(name)


def jobs(name, refs):
    for key, case in refs.items():
        if case["language"] == "en":
            continue
        yield key, "hi"
        if name in {"base", "small"} and case["language"] == "hinglish":
            yield key, "en"


def run(name, refs, fingerprints):
    path = CACHE / f"paired_{name}.jsonl"
    previous = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()] if path.exists() else []
    done = {(r["id"], r["mode"]): r for r in previous}
    proc = psutil.Process()
    decoder = None
    rows = []
    for key, mode in jobs(name, refs):
        audio = sample(key, "clean")
        pcm = sha256(audio.samples.tobytes()).hexdigest()
        assert pcm == fingerprints[key]
        if (key, mode) in done:
            row = done[key, mode]
            assert row["pcm"] == pcm and row["provider"] == name
        else:
            watchdog = Timer(120, lambda: os._exit(124))
            watchdog.start()
            try:
                proc.cpu_percent()
                start = perf_counter()
                cold = decoder is None
                if cold:
                    decoder = engine(name)
                load = round((perf_counter()-start)*1000)
                result = decoder.recognize(audio, mode)
                elapsed = round((perf_counter()-start)*1000)
                memory = proc.memory_info()
                row = dict(**asdict(result), id=key, provider=name, pcm=pcm, condition="clean", mode=mode,
                           cold=cold, load_ms=load, wall_ms=elapsed, cpu=proc.cpu_percent()/psutil.cpu_count(),
                           peak_mib=round(getattr(memory,"peak_wset",memory.rss)/2**20,2))
                with path.open("a", encoding="utf8") as out:
                    out.write(json.dumps(row, ensure_ascii=False)+"\n")
                print(name, key, mode, elapsed, flush=True)
            finally:
                watchdog.cancel()
        rows.append(row)
    return rows


def publish(refs, fingerprints):
    groups, startup, cases = [], {}, {}
    for name in MODELS:
        path = CACHE / f"paired_{name}.jsonl"
        rows = [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]
        assert [(r["id"],r["mode"]) for r in rows] == list(jobs(name,refs))
        assert all(r["pcm"] == fingerprints[r["id"]] and r["provider"] == name for r in rows)
        startup[name] = dict(first_ms=rows[0]["wall_ms"], initialization_ms=rows[0]["load_ms"],
                             peak_mib=max(r["peak_mib"] for r in rows), count=len(rows),
                             median_cpu=round(median(r["cpu"] for r in rows),2))
        cases[name] = {}
        for letter,key in dict(**CASES, paragraph="paragraph").items():
            for r in rows:
                if r["id"] == key:
                    cases[name][letter+"_"+r["mode"]] = compare(refs[key], r["transcript"])["mismatches"]
        for lang in ("hi", "hinglish"):
            for mode in ("hi", "en"):
                pairs = [(refs[r["id"]], r) for r in rows if r["id"] != "paragraph"
                         and refs[r["id"]]["language"] == lang and r["mode"] == mode]
                for source, condition in [("all","clean"), ("human","clean"), ("synthetic","clean"),
                                          ("synthetic","development"), ("synthetic","held")]:
                    selected = [(c,r) for c,r in pairs if (source == "all" or ("filename" in c) == (source == "human"))
                                and (condition == "clean" or c.get("split") == condition)]
                    if selected:
                        scores = summarize(selected)
                        scores.pop("failures")
                        groups.append(dict(model=name, source=source, language=lang, mode=mode,
                                           condition=condition, **scores))
    result = dict(groups=groups, startup=startup, cases=cases,
                  hardware="Core i5-13420H · 16 GB · CPU · Whisper INT8 · Indic FP32", recommendation="base")
    (ROOT/"step19_7b_paired.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n", encoding="utf8")


if __name__ == "__main__":
    refs = references()
    fingerprints = json.loads((ROOT/"step19_7b_results.json").read_text(encoding="utf8"))["fingerprints"]
    if sys.argv[1] == "publish":
        publish(refs, fingerprints)
    elif sys.argv[1] in MODELS:
        run(sys.argv[1], refs, fingerprints)
    else:
        sys.exit("Choose one provider or publish.")
