"""Fixed approved revisions. No Hub client in the inference path."""
from pathlib import Path

CACHE = Path.home() / ".cache" / "jansathi-speech"
SNAPSHOTS = {
    "indic_hi": ("indicconformer_stt_hi_hybrid_ctc_rnnt_large", "deada84ce880997c56ee933aa21571d768264700"),
    "indic_multi": ("indic-conformer-600m-multilingual", "2a77d305038dfc502fd9464e7d028b90381976cb"),
}
NEMO = "indicconformer_stt_hi_hybrid_rnnt_large.nemo"


def directory(model):
    return CACHE / SNAPSHOTS[model][0]


def installed(model):
    base = directory(model)
    required = [NEMO, "hi.json", "hindi.ckpt"] if model == "indic_hi" else [
        "assets/encoder.onnx", "assets/preprocessor.ts", "assets/ctc_decoder.onnx"]
    return (base / (SNAPSHOTS[model][1] + ".verified")).is_file() and all(
        (base / name).is_file() for name in required)
