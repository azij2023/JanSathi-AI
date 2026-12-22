"""Opt-in acquisition of public test material and local synthetic audio. No user files."""
import argparse
import csv
import io
import json
from pathlib import Path
import sys
import tarfile
import urllib.request

ROOT = Path(__file__).resolve().parent
CACHE = Path.home() / ".cache" / "jansathi-speech"
FLEURS = "70bb2e84b976b7e960aa89f1c648e09c59f894dd"
PIPER = "97f2183611472245675bc257b5849a85ad0e853e"


def human(lang):
    """Stream a bounded prefix. Never extract archive paths."""
    url = f"https://huggingface.co/datasets/google/fleurs/resolve/{FLEURS}/data/{lang}/"
    with urllib.request.urlopen(url + "test.tsv", timeout=60) as response:
        labels = {r[1]: r for r in csv.reader(io.StringIO(response.read().decode()), delimiter="\t", quoting=csv.QUOTE_NONE)}
    manifest = CACHE / f"{lang}.json"
    if manifest.exists():
        return
    records = []
    req = urllib.request.Request(url + "audio/test.tar.gz", headers={"Range": "bytes=0-16777215"})
    with urllib.request.urlopen(req, timeout=90) as response, tarfile.open(mode="r|gz", fileobj=response) as archive:
        for entry in archive:
            name = Path(entry.name).name
            if name not in labels or not entry.isfile() or entry.size > 1800000:
                continue
            row = labels[name]
            if any(r["sentence"] == row[0] for r in records):
                continue
            key = f"human_{lang}_{len(records)+1}"
            payload = archive.extractfile(entry).read()
            if not payload.startswith(b"RIFF"):
                continue
            (CACHE / (key + ".wav")).write_bytes(payload)
            records.append(dict(id=key, language=lang[:2], filename=name, sentence=row[0], reference=row[2]))
            if len(records) == 5:
                break
    assert len(records) == 5
    manifest.write_text(json.dumps(records, ensure_ascii=False), encoding="utf8")
    print(lang, [(r["sentence"], r["filename"]) for r in records], flush=True)


def synthetic(references='step19_6_references.json'):
    sys.path.insert(0, str(CACHE / "tools"))
    sys.path.insert(0, str(ROOT.parent))
    from huggingface_hub import hf_hub_download
    from piper import PiperVoice
    import wave
    from evaluation.run_step19_5_audio import synthetic_voice

    name = "hi/hi_IN/pratham/medium/hi_IN-pratham-medium.onnx"
    for ext in [".json", ""]:
        model = hf_hub_download("rhasspy/piper-voices", name + ext, revision=PIPER, local_files_only=True)
    voice = PiperVoice.load(model)
    for case in json.loads((ROOT / references).read_text(encoding="utf8")):
        path = CACHE / (case["id"] + ".wav")
        if path.exists():
            continue
        text = case.get("synthesis", case["reference"])
        if case["language"] == "en":
            audio = synthetic_voice(text)
        else:
            buf = io.BytesIO()
            with wave.open(buf, "wb") as stream:
                voice.synthesize_wav(text, stream)
            audio = buf.getvalue()
        path.write_bytes(audio)
        print(case["id"], len(audio), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["public", "synthetic"])
    CACHE.mkdir(parents=True, exist_ok=True)
    if parser.parse_args().mode == "public":
        for locale in ["hi_in", "en_us"]:
            human(locale)
    else:
        synthetic()
