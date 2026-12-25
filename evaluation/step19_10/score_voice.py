"""Reduce authorized synthetic captures to scores. No raw transcript goes into output."""
import json
import re
import sys
from pathlib import Path
import unicodedata

root = Path(__file__).resolve().parents[1]
refs = {x["id"]: x for x in json.loads((root/"step19_6_references.json").read_text(encoding="utf8"))}


def words(text):
    return re.sub(r"[.,!?।]", " ", text.casefold()).split()


def errors(ref, hyp):
    prev = list(range(len(hyp)+1))
    for i, a in enumerate(ref):
        row = [i+1]
        for j, b in enumerate(hyp):
            row.append(min(prev[j+1]+1, row[-1]+1, prev[j]+(a != b)))
        prev = row
    return prev[-1]


def score(captures):
    rows = []
    for c in captures:
        ref = refs[c["clip"]]
        text = c["transcript"]
        scripts = sorted({unicodedata.name(x, "OTHER").split()[0] for x in text if x.isalpha()})
        row = {k:c.get(k) for k in ("clip","model","processing_time_ms","elapsed_ms","fallback_reason","field")}
        row.update(scripts=scripts, raw_errors=errors(words(ref["reference"]), words(text)),
                   reference_words=len(words(ref["reference"])),
                   roman_exact=words(c["sent"]) == words(ref["roman"]),
                   user_edited=c["sent"] != (c["roman_transcript"] or text))
        rows.append(row)
    return dict(captures=rows, wer=sum(x["raw_errors"] for x in rows)/sum(x["reference_words"] for x in rows),
                raw_exact=sum(x["raw_errors"] == 0 for x in rows),
                roman_exact=sum(x["roman_exact"] for x in rows))


if __name__ == "__main__":
    result = {}
    for name, file in zip(("before", "after", "responsive"), sys.argv[1:4], strict=True):
        session = json.loads(Path(file).read_text(encoding="utf8"))[0]
        result[name] = score(session["captures"][:10 if name == "responsive" else 5])
        for k in ("first_ms", "profile_ms", "assisted_ms", "elapsed_ms"):
            if k in session:
                result[name][k] = session[k]
        for k in ("first", "profile", "assisted", "corrected"):
            if k in session:
                result[name][k] = {f:session[k].get(f) for f in ("facts", "checks", "complete")}
    Path(sys.argv[4]).write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")
