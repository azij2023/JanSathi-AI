"""Reduce recorded outcomes without losing first failure, step errors or timing samples."""
from collections import Counter
import json
import math
from pathlib import Path
from statistics import median
import sys


def timing(values):
    return [len(values),values[0],round(median(values),2),sorted(values)[math.ceil(len(values)*.95)-1]]


def counts(rows):
    steps = [s for x in rows for s in x["steps"]]
    return dict(n=len(rows),full=sum(not x["first_failure"] for x in rows),
                endpoint=sum(not x["steps"][-1]["errors"] for x in rows),
                turns=len(steps),clean_turns=sum(not s["errors"] for s in steps),
                errors=Counter(e for s in steps for e in s["errors"]),
                workflow=timing([s["workflow_ms"] for s in steps]),
                report=timing([s["report_ms"] for s in steps]))


def summarize(rows):
    return {lang:counts([x for x in rows if x["lang"]==lang or lang=="all"])
            for lang in ["all","en","hi","hinglish"] if lang=="all" or any(x["lang"]==lang for x in rows)}


if __name__=="__main__":
    for f in sys.argv[1:]:
        print(Path(f).name,json.dumps(summarize(json.loads(Path(f).read_text(encoding="utf8")))))
