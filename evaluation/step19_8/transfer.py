"""Additional public-mode transfer checks. Demo prompt preconditions need not hold."""
import asyncio
import json
import sys
from pathlib import Path
from time import perf_counter

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root.parent),str(root)]
import run_step19_7c as c
import run_step19_7d as d
import run_step19_7e as e
from backend import config


async def run():
    assert config.CITIZEN_SERVICE_MODE == "public" and not config.GROQ_API_KEY
    flow = d.Workflow()
    def cases(s):
        return json.loads((root/f"step19_7{s}_cases.json").read_text(encoding="utf8"))
    states = await d.seeds(flow)
    result = {"pending":{k:v.pending_field for k,v in states.items()},"D":[],"E":[],"C":[]}
    for x in cases("d"):
        t = await flow._turn(states[x["task"]].model_copy(deep=True),x["message"],x["lang"],perf_counter())
        result["D"].append([x["id"],x["lang"],d.observed(x["task"],t)==x["expected"]])
    for x in cases("e"):
        y = await e.replay(flow,x)
        result["E"].append([x["id"],x["language"],y["exact"]])
    for x in cases("c"):
        y = await c.replay(flow,x)
        result["C"].append([x["id"],x["language"],y["checks"]["complete"]])
    with Path(sys.argv[1]).open("x") as f:
        json.dump(result,f,indent=1)


asyncio.run(run())
