"""Fresh local inference for negative statements. No audio retained by this replay."""
import json
from time import perf_counter
from run_step19_7b_paired import engine, sample, ROOT
from backend.voice.roman import roman_hindi
from backend.voice.scoring import entities


def main():
    start = perf_counter()
    decoder = engine("indic_multi_rnnt")
    result = dict(initialization_ms=round(1000*(perf_counter()-start)), rows=[])
    for name in ("step19_6", "step19_7b"):
        for case in json.loads((ROOT/f"{name}_references.json").read_text(encoding="utf8")):
            expected = case["expected"]
            if "missing" not in expected.values() or case["language"] == "en":
                continue
            start = perf_counter()
            audio = sample(case["id"], "clean")
            end = perf_counter()
            raw = decoder.recognize(audio,"hi")
            elapsed = round(1000*(perf_counter()-end))
            roman = roman_hindi(raw.transcript) or raw.transcript
            row = dict(id=case["id"], expected=expected, original=raw.transcript, roman=roman,
                       raw_fields=entities(raw.transcript), roman_fields=entities(roman),
                       preparation_ms=round(1000*(end-start),2), inference_ms=elapsed)
            print(row)
            result["rows"].append(row)
    (ROOT/"step19_7c_audio_revised.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")


if __name__ == "__main__":
    main()
