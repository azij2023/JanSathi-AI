"""Hindi-only offline alternative. Isolated wheels and weights outside the application."""
import json
import os
import sys
from threading import Timer
from time import perf_counter
import zipfile
from dataclasses import asdict

import psutil

from run_step19_7b_audio import CACHE, ROOT, CASES, references, sample, sha256
from backend.voice.vosk_worker import DIR, NAME, Hindi
from backend.voice.scoring import compare
from score_step19_7b import summarize

def main():
    archive = DIR/(NAME+".zip")
    if sha256(archive.read_bytes()).hexdigest() != "7c50a10866889f0ac21d912c20537a055a597ed09fc1d3e5bcd798f9f0017e48":
        raise ValueError("Unexpected model archive")
    if not (DIR/NAME).exists():
        with zipfile.ZipFile(archive) as z:
            z.extractall(DIR)
    refs = references()
    paired = json.loads((ROOT/"step19_7b_results.json").read_text(encoding="utf8"))["fingerprints"]
    proc = psutil.Process()
    data, cases = [], {}
    engine = None
    for key,c in refs.items():
        if c["language"]=="en":
            continue
        start = perf_counter()
        a = sample(key,"clean")
        prep = round(1000*(perf_counter()-start),2)
        assert sha256(a.samples.tobytes()).hexdigest()==paired[key]
        proc.cpu_percent()
        start = perf_counter()
        cold = engine is None
        if cold:
            engine = Hindi()
            init = round((perf_counter()-start)*1000,2)
        r = engine.recognize(a,"hi")
        elapsed = round((perf_counter()-start)*1000,2)
        if cold:
            first = elapsed
        row = dict(**asdict(r),cold=cold,condition="clean",id=key,prep=prep,
                   cpu=proc.cpu_percent()/psutil.cpu_count())
        if key != "paragraph":
            data.append((c,row))
        for letter,k in dict(**CASES,paragraph="paragraph").items():
            if key==k:
                cases[letter] = compare(c,r.transcript)["mismatches"]
        print(key,r.processing_time_ms,flush=True)
    from statistics import median
    result = dict(model=NAME,first_ms=first,initialization_ms=init,
                  peak_mib=round(proc.memory_info().peak_wset/2**20,2),count=len(data)+1,
                  median_cpu=round(median(r["cpu"] for _,r in data),2),
                  median_prep_ms=median(r["prep"] for _,r in data),cases=cases)
    for lang in ("hi","hinglish"):
        pairs = [(c,r) for c,r in data if c["language"]==lang]
        result[lang] = summarize(pairs)
        for kind in ("human","synthetic","held"):
            group = [(c,r) for c,r in pairs if (c.get("split")==kind if kind=="held"
                     else ("filename" in c)==(kind=="human"))]
            if group:
                result[lang+"_"+kind] = summarize(group)
    (ROOT/"step19_7b_vosk.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")


if __name__=="__main__":
    os.environ.update(OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",HF_HUB_OFFLINE="1",GROQ_API_KEY=" ")
    guard = Timer(240,lambda:os._exit(124))
    guard.start()
    try:
        main()
    finally:
        guard.cancel()
