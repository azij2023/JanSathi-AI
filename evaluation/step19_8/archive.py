"""Build a compact lossless record of the eight measurement outputs. No session objects."""
import json
from pathlib import Path
import sys
import re

def unpack(archive, name):
    return [dict(id=case,lang=language,first_failure=first,
                 steps=[dict(archive["observations"][ref],workflow_ms=ms,report_ms=report)
                        for ref,ms,report in steps])
            for case,language,first,steps in archive["runs"][name]]


def pack(files):
    table = {}
    result = dict(observations=[],runs={})
    for path in files:
        rows = json.loads(path.read_text(encoding="utf8"))
        output = result["runs"][path.stem] = []
        for row in rows:
            steps = []
            for step in row["steps"]:
                obs = {k:v for k,v in step.items() if k not in ("workflow_ms","report_ms")}
                key = json.dumps(obs,sort_keys=True)
                if key not in table:
                    table[key] = len(table)
                    result["observations"].append(obs)
                steps.append([table[key],step["workflow_ms"],step["report_ms"]])
            output.append([row["id"],row["lang"],row["first_failure"],steps])
        assert rows == unpack(result,path.stem)
    return result


if __name__=="__main__":
    root = Path(sys.argv[1])
    payload = pack(root/(name+".json") for name in sys.argv[2:])
    text = json.dumps(payload,ensure_ascii=False,separators=(",",":"))
    assert not re.search(r"session_id|JS-[0-9a-fA-F]{4}-|[A-Z]:\\|[a-f0-9]{24}",text)
    with (root/"observations.json").open("x",encoding="utf8") as f:
        f.write(text+"\n")
