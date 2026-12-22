"""Offline development harness. Only the built-in synthetic suite may write metrics."""
import argparse
from contextlib import contextmanager
from dataclasses import asdict
from io import BytesIO
import json
import logging
import os
from pathlib import Path
import re
import subprocess
import sys
from time import perf_counter
import wave

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parent))
os.environ.update(HF_HUB_OFFLINE="1", GROQ_API_KEY=" ", WHISPER_MODEL="base", PERSISTENCE_ENABLED="false")
import numpy as np
import psutil

from backend import config
from backend.intelligence.deterministic_extraction import extract_deterministic_facts
from backend.intelligence.normalization import find_numeric_mentions
from backend.voice import transcription as speech
from backend.voice.audio_validation import AudioValidationError, decode_audio

EN = "School, student, class, scholarship, annual income, family income, examination, percentage, marksheet, income certificate, education assistance."
HI = "विद्यालय, विद्यार्थी, कक्षा, छात्रवृत्ति, सालाना आय, पारिवारिक आय, परीक्षा, प्रतिशत, अंकतालिका, आय प्रमाण पत्र, शिक्षा सहायता।"
PROFILES = {
    "baseline": {}, "greedy": {"beam_size": 1, "temperature": 0.0},
    "repeat_guard": {"temperature": 0.0, "no_repeat_ngram_size": 6},
    "padding": {"vad_parameters": {"speech_pad_ms": 600}},
    "sensitive_vad": {"vad_parameters": {"threshold": 0.35, "speech_pad_ms": 400}},
    "vocabulary": {"initial_prompt": EN},
    "bilingual": {"initial_prompt": HI + " " + EN},
}


def distance(left, right):
    last = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        row = [i]
        for j, b in enumerate(right, 1):
            row.append(min(row[-1]+1, last[j]+1, last[j-1]+(a != b)))
        last = row
    return last[-1]


def comparison(reference, actual):
    def clean(s):
        return " ".join(re.sub(r"[,।.!?;:]", "", s.casefold()).split())
    a, b = clean(reference), clean(actual)
    return {k: [distance(x, y), len(x)] if x else None
            for k, x, y in (("word_errors", a.split(), b.split()), ("character_errors", a, b))}


def inspect_text(text):
    facts = extract_deterministic_facts(text)
    display = text
    for n in reversed(find_numeric_mentions(text)):
        display = display[:n.start] + str(n.value) + ("%" if n.unit == "percent" else " INR" if n.unit == "rupees" else "") + display[n.end:]
    return display, {k: v.value for k, v in facts.fields.items() if k != "detected_language"}


def wav(samples):
    output = BytesIO()
    with wave.open(output, "wb") as stream:
        stream.setnchannels(1)
        stream.setsampwidth(2)
        stream.setframerate(16000)
        stream.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())
    return output.getvalue()


@contextmanager
def experiment(profile, language):
    # Process-local override on the real cached decoder, never a server option.
    if profile == "baseline":
        yield
        return
    model = speech._get_model()
    original = model.transcribe
    options = dict(PROFILES[profile])
    if profile == "vocabulary" and language == "hi":
        options["initial_prompt"] = HI
    def decode(samples, **kwargs):
        return original(samples, **{**kwargs, **options})
    model.transcribe = decode
    try:
        yield
    finally:
        model.transcribe = original


def run(audio, language, profile):
    start = perf_counter()
    with experiment(profile, language):
        result = speech._transcribe_sync(audio, language)
    data = asdict(result)
    data["wall_ms"] = round((perf_counter()-start)*1000, 2)
    data["signal"] = asdict(audio.signal)
    data["rss_mib"] = round(psutil.Process().memory_info().rss / 1048576, 1)
    return data


def synthetic_voice(phrase):
    # Only fixed English phrases supplied by suite() are synthesized.
    command = """
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$s.SelectVoice('Microsoft David Desktop')
$m = New-Object System.IO.MemoryStream
$s.SetOutputToWaveStream($m)
$s.Speak($env:JANSATHI_TEST_PHRASE)
$s.SetOutputToNull()
[Console]::OpenStandardOutput().Write($m.ToArray(), 0, $m.Length)
$s.Dispose()
$m.Dispose()
"""
    return subprocess.check_output(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", command],
                                   env={**os.environ, "JANSATHI_TEST_PHRASE": phrase})


def suite():
    sentence = "My son is in class eleven. Our annual family income is one hundred and fifty thousand rupees."
    reference = "My son is in class 11. Our annual family income is 150000 rupees."
    expected = dict(beneficiary="son", education_level="Class 11", income_amount=150000,
                    income_period="annual", income_owner="family")
    normal = decode_audio(synthetic_voice(sentence))
    short = decode_audio(synthetic_voice("Yes."))
    quiet = decode_audio(wav(normal.samples * 0.015))
    silent = decode_audio(wav(np.zeros(16000)))
    rows = []
    for name, audio, ref, language in [
        ("normal", normal, reference, "en"), ("automatic", normal, reference, "auto"),
        ("short", short, "Yes", "en"), ("quiet", quiet, reference, "en"), ("silence", silent, "", "en"),
    ]:
        for profile in PROFILES:
            row = run(audio, language, profile)
            text = row.pop("transcript")
            row.update(sample=name, profile=profile, **comparison(ref, text))
            if ref == reference:
                _, facts = inspect_text(text)
                row["critical"] = [sum(facts.get(k) == v for k, v in expected.items()), len(expected)]
                row["numeric"] = [sum(facts.get(k) == expected[k] for k in ("education_level", "income_amount")), 2]
                row["spoken_form"] = comparison(sentence, text)
            rows.append(row)
            print(name, profile, row["outcome"], row["processing_time_ms"], row["word_errors"], row.get("critical"), flush=True)
    return dict(synthetic_only=True, voice="Microsoft David Desktop", reference=reference, spoken=sentence,
                initialization_ms=speech.model_initialization_ms(), profiles=PROFILES, rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--save", action="store_true", help="Only for built-in synthetic comparisons")
    parser.add_argument("--file", type=Path, help="Authorized local audio. Omit to choose via file dialog.")
    parser.add_argument("--reference-file", type=Path)
    parser.add_argument("--preview", action="store_true", help="Play the decoded file locally on Windows")
    parser.add_argument("--language", choices=("hi", "en", "auto"), default="auto")
    parser.add_argument("--profile", choices=PROFILES, default="baseline")
    parser.add_argument("--compare", action="store_true")
    args = parser.parse_args()
    logging.disable(logging.INFO)
    if args.synthetic:
        if args.file or args.reference_file:
            parser.error("Synthetic suite cannot use personal inputs.")
        result = suite()
        if args.save:
            (ROOT / "step19_5_audio_results.json").write_text(json.dumps(result, indent=2, ensure_ascii=False)+"\n", encoding="utf8")
        return
    if args.save:
        parser.error("Local recordings are never saved by this tool.")
    if not args.file:
        from tkinter import filedialog
        path = filedialog.askopenfilename(title="Choose authorized local test audio")
        if not path:
            return
        args.file = Path(path)
    with args.file.open("rb") as stream:
        payload = stream.read(config.WHISPER_MAX_FILE_BYTES+1)
    if len(payload) > config.WHISPER_MAX_FILE_BYTES:
        raise AudioValidationError("too_large")
    audio = decode_audio(payload)
    if args.preview:
        import winsound
        winsound.PlaySound(wav(audio.samples), winsound.SND_MEMORY)
    ref = args.reference_file.read_text(encoding="utf-8-sig") if args.reference_file else None
    for profile in PROFILES if args.compare else [args.profile]:
        row = run(audio, args.language, profile)
        normalized, fields = inspect_text(row["transcript"])
        row.update(profile=profile, normalized=normalized, entities=fields)
        if ref:
            row.update(comparison(ref, row["transcript"]))
            expected = inspect_text(ref)[1]
            for label, keys in (("numeric", {"income_amount", "education_level", "previous_exam_level", "marks_percentage"}),
                                ("critical", {"income_amount", "income_owner", "income_period", "beneficiary",
                                              "education_level", "previous_exam_level", "marks_percentage", "student_status"})):
                known = keys & expected.keys()
                row[label] = [sum(fields.get(k) == expected[k] for k in known), len(known)] if known else None
        print(json.dumps(row, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (AudioValidationError, speech.TranscriptionServiceError) as error:
        sys.exit(error.kind)
    except OSError:
        sys.exit("Could not read or play local input.")
