"""Offline CPU inference. Only synthetic samples are read from the local fixture cache."""
import json
import subprocess
import sys
from time import perf_counter
import numpy as np
import psutil

from prepare_step19_6 import synthetic, ROOT, CACHE
from run_step19_7b_paired import engine, sample
from evaluation.run_step19_5_audio import wav
from backend.voice.audio_validation import decode_audio

SOURCE = "step19_7d_audio_cases.json"
CASES = json.loads((ROOT/SOURCE).read_text(encoding="utf8"))
ENGINES = {"indic_multi_rnnt":["hi"],"indic_hi":["hi"],"vosk_hi":["hi"],
           "base":["en","auto"],"small":["en","auto","hi"]}


def clip(case, variant):
    x = sample(case["id"],"clean").samples
    if variant=="fast":
        x = np.interp(np.arange(0,len(x),1.14),np.arange(len(x)),x)
    elif variant=="noisy":
        x = x + np.random.default_rng(1974).normal(size=len(x))*np.sqrt(np.mean(x*x)/10)
    elif variant=="silence":
        x = np.zeros(32000)
    return decode_audio(wav(x))


def run(name):
    proc=psutil.Process()
    start=perf_counter()
    model=engine(name)
    init=round(1000*(perf_counter()-start))
    path=CACHE/("d19_"+name+".jsonl")
    done=set()
    if path.exists():
        done={(r["id"],r["variant"],r["mode"]) for r in map(json.loads,path.read_text(encoding="utf8").splitlines())}
    with path.open("a",encoding="utf8") as out:
        for variant in (["clean","fast","noisy","silence"] if name=="indic_multi_rnnt" else ["clean"]):
            for case in (CASES[:1] if variant=="silence" else CASES):
                for mode in ENGINES[name]:
                    if (case["id"],variant,mode) in done:
                        continue
                    start=perf_counter()
                    audio=clip(case,variant)
                    now=perf_counter()
                    result=model.recognize(audio,mode)
                    row=dict(id=case["id"],variant=variant,model=name,mode=mode,init_ms=init,
                             prep_ms=round(1000*(now-start),1),ms=round(1000*(perf_counter()-now)),
                             peak_mib=round(proc.memory_info().peak_wset/2**20),
                             seconds=round(audio.duration_seconds,2),text=result.transcript)
                    print(json.dumps(row,ensure_ascii=False),file=out,flush=True)
                    print(name,mode,variant,case["id"],row["ms"],flush=True)


if __name__=="__main__":
    if len(sys.argv)==1:
        subprocess.run([sys.executable,__file__,"prepare"],check=True)
        for key in ENGINES:
            subprocess.run([sys.executable,__file__,key],check=True)
    elif sys.argv[1]=="prepare":
        synthetic(SOURCE)
    else:
        run(sys.argv[1])
