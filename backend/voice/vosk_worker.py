"""Isolated optional Windows Hindi decoder. stdin holds only mono float32 PCM."""
from dataclasses import asdict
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
from backend.voice.audio_validation import DecodedAudio
from backend.voice.quality import assess_output, signal_status
from backend.voice.transcription import TranscriptionResult, TranscriptionServiceError

CACHE = Path.home()/".cache"/"jansathi-speech"
DIR = CACHE/"vosk-b"
NAME = "vosk-model-small-hi-0.22"


class Hindi:
    def __init__(self):
        sys.path[:0] = [str(DIR),str(DIR/"lib")]
        import vosk
        vosk.SetLogLevel(-1)
        self.vosk = vosk
        self.model = vosk.Model(str(DIR/NAME))

    def recognize(self,audio,language):
        if language != "hi":
            raise TranscriptionServiceError("unsupported_language")
        start = perf_counter()
        rec = self.vosk.KaldiRecognizer(self.model,16000)
        pcm = np.clip(np.rint(audio.samples*32768),-32768,32767).astype("<i2").tobytes()
        parts = []
        for i in range(0,len(pcm),8000):
            if rec.AcceptWaveform(pcm[i:i+8000]):
                parts.append(json.loads(rec.Result())["text"])
        parts.append(json.loads(rec.FinalResult())["text"])
        text = " ".join(filter(None,parts))
        script, reasons = assess_output(text,"hi",None,[])
        outcome, warnings = signal_status(audio.signal, None, text)
        return TranscriptionResult(text,None,"hi",audio.duration_seconds,round(1000*(perf_counter()-start)),
            bool(text),NAME,None,effective_language="hi",output_script=script,review_reasons=reasons,
            requested_model=NAME, outcome=outcome, signal_warnings=warnings)



if __name__ == "__main__":
    data = sys.stdin.buffer.read(16000*30*4+1)
    if not data or len(data)>16000*30*4 or len(data)%4:
        sys.exit(2)
    samples = np.frombuffer(data, dtype="<f4")
    clip = DecodedAudio(samples,len(samples)/16000,"pcm")
    started = perf_counter()
    engine = Hindi()
    load_ms = round(1000*(perf_counter()-started))
    result = engine.recognize(clip,"hi")
    payload = asdict(result)
    payload.update(initialization_ms=load_ms, worker_mib=round(psutil.Process().memory_info().rss/2**20,1))
    print(json.dumps(payload))
