"""Review signals only. Never rewrite speech or infer facts from decoder scores."""
import re
import unicodedata
from typing import Literal

Script = Literal["none", "Latin", "Devanagari", "Arabic", "other", "mixed"]
Issue = Literal["empty", "unexpected_script", "repetition", "weak_audio", "uncertain_language", "low_volume", "clipping"]
Outcome = Literal["silent", "vad_rejected", "no_text", "transcribed"]


def signal_status(signal, retained, transcript):
    if transcript:
        outcome = "transcribed"
    elif signal and signal.peak == 0:
        outcome = "silent"
    else:
        outcome = "vad_rejected" if retained == 0 else "no_text"
    warnings = []
    if signal and signal.peak > 0 and signal.rms < 0.005:
        warnings.append("low_volume")
    if signal and signal.clipping_ratio > 0.005:
        warnings.append("clipping")
    return outcome, tuple(warnings)


def scripts_in(text: str) -> set[str]:
    scripts = set()
    for char in text:
        if char.isalpha():
            name = unicodedata.name(char, "")
            scripts.add(next((s for s in ("Arabic", "Devanagari", "Latin")
                              if s.upper() in name), "other"))
    return scripts


def repetitive(text: str) -> bool:
    # Exclude numbers from the character test so e.g. 1000000 is preserved.
    if re.search(r"([^\d\s])\1{5,}", text, re.I):
        return True
    words = re.sub(r"[^\w\s\u0900-\u097f\u0600-\u06ff]", " ", text.casefold()).split()
    for width in range(1, min(9, len(words) // 3 + 1)):
        repeats = 5 if width == 1 else 3
        for start in range(len(words) - width * repeats + 1):
            if words[start:start + width] * repeats == words[start:start + width * repeats]:
                return True
    return False


def assess_output(text, language, probability, segments) -> tuple[Script, tuple[Issue, ...]]:
    if not text:
        return "none", ("empty",)
    scripts = scripts_in(text)
    script = "mixed" if len(scripts) > 1 else next(iter(scripts), "none")
    issues = []
    if (scripts & {"Arabic", "other"} or (language == "en" and "Devanagari" in scripts)
            or (language == "hi" and scripts and "Devanagari" not in scripts)):
        issues.append("unexpected_script")
    if repetitive(text):
        issues.append("repetition")
    if not any(c.isalnum() for c in text) or any(
        getattr(s, "avg_logprob", 0) < -1.2 or getattr(s, "compression_ratio", 0) > 2.4
        or getattr(s, "no_speech_prob", 0) > 0.85 for s in segments
    ):
        issues.append("weak_audio")
    if probability is not None and (probability < 0.5 or language not in {"hi", "en"}):
        issues.append("uncertain_language")
    return script, tuple(issues)
