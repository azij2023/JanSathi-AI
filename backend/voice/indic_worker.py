"""Optional CPU worker. Receives only bounded mono PCM on stdin and a fixed provider ID."""
from dataclasses import asdict
from itertools import groupby
import json
import os
from pathlib import Path
import sys
from time import perf_counter

if __name__ == "__main__":
    os.environ.update(OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", HF_HUB_OFFLINE="1")
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import psutil
from backend.voice.indic_assets import directory, installed, SNAPSHOTS
from backend.voice.audio_validation import DecodedAudio
from backend.voice.quality import assess_output, signal_status
from backend.voice.transcription import TranscriptionResult, TranscriptionServiceError


def render(tokens, vocab, rnnt):
    if not rnnt:
        tokens = (key for key, _ in groupby(tokens))
    return "".join(vocab[t] for t in tokens if t != 256).replace("▁", " ").strip()


class Indic:
    def __init__(self, name):
        model = name.removesuffix("_rnnt")
        if model not in SNAPSHOTS or not installed(model):
            raise TranscriptionServiceError("model_unavailable")
        import torch
        torch.set_num_threads(4)
        self.name = name
        self.rnnt = model != name
        if model == "indic_hi":
            from backend.voice.indic_hindi import HindiEncoder
            self.engine = HindiEncoder(directory(model))
        else:
            from backend.voice.indic_multi import MultilingualEncoder
            self.engine = MultilingualEncoder(directory(model) / "assets", self.rnnt)

    def recognize(self, audio, language):
        if language != "hi":
            raise TranscriptionServiceError("unsupported_language")
        import torch
        start = perf_counter()
        text = ""
        if np.any(audio.samples) and len(audio.samples) > 256:
            with torch.inference_mode():
                encoded = self.engine.encode(torch.tensor(audio.samples).unsqueeze(0))
                tokens = self.engine.rnnt(encoded) if self.rnnt else self.engine.ctc(encoded)
                text = render(tokens, self.engine.vocab, self.rnnt)
        script, reasons = assess_output(text, "hi", None, [])
        outcome, warnings = signal_status(audio.signal, None, text)
        return TranscriptionResult(text, None, "hi", audio.duration_seconds, round(1000*(perf_counter()-start)),
            bool(text), self.name, None, effective_language="hi", output_script=script, review_reasons=reasons,
            requested_model=self.name, outcome=outcome, signal_warnings=warnings)


if __name__ == "__main__":
    limit = 16000 * 30 * 4
    data = sys.stdin.buffer.read(limit + 1)
    if not data or len(data) > limit or len(data) % 4:
        sys.exit(2)
    samples = np.frombuffer(data, dtype="<f4")
    clip = DecodedAudio(samples, len(samples)/16000, "pcm")
    start = perf_counter()
    engine = Indic(sys.argv[1])
    load_ms = round(1000*(perf_counter()-start))
    payload = asdict(engine.recognize(clip, "hi"))
    payload.update(initialization_ms=load_ms, worker_mib=round(psutil.Process().memory_info().rss/2**20, 1))
    print(json.dumps(payload))
