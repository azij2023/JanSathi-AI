"""Compare literal v1 and v2 expectations on the very same synthetic API responses."""
import asyncio
import json
from pathlib import Path
from unittest.mock import patch

import run_step19_3_evaluation as original

ROOT = Path(__file__).resolve().parent


def main():
    changes = json.loads((ROOT / "step19_3_v2_expectations.json").read_text(encoding="utf8"))
    assess = original.assess
    revised = []

    def compare(case, history, state, report):
        old = assess(case, history, state, report)
        update = changes.get(str(case["id"]), {}).get("expected", {})
        new = {**case, "expected": {**case["expected"], **update}}
        row = assess(new, history, state, report)
        revised.append(dict(id=case["id"], name=case["name"], v1=old["failures"], v2=row["failures"],
                            observed={k: row["actual"][k] for k in update}))
        return old

    with patch.object(original, "assess", compare):
        run = asyncio.run(original.evaluate())
    failures = [r["id"] for r in revised if r["v2"]]
    output = dict(original=run["summary"], v2_matched=len(revised)-len(failures),
                  v2_failed=failures, cases=revised)
    (ROOT / "step19_5_journey_results.json").write_text(
        json.dumps(output, ensure_ascii=False, indent=2)+"\n", encoding="utf8")
    print("v2 failures", failures)
    return bool(failures)


if __name__ == "__main__":
    raise SystemExit(main())
