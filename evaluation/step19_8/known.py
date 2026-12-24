"""Score the historical UI captures without rewriting the earlier manual judgments."""
import json
import re
import sys
from pathlib import Path

patterns = [
    "expired","expired","renewal","case","continue","available","school","school","SVMCM portal",
    "certificate","certificate","enrollment","3,20,000","case","nahi hai","expired","renewal",
    "fresh","comparison","catalog","authority","scholarship","school","missing","status",
    "receipt","expire","YYYY-MM-DD","substitute","receipt","2026-27","pending","case","proof|certificate",
    "renewal","madad","madad","daughter","domicile","domicile"
]


def score(x):
    i = x["id"]
    turns = [t[0] for t in x["turns"]]
    if x["errors"]:
        return False
    if not i:
        return (sum("Fresh application ya renewal?" in t for t in turns)==1
                and "Fresh application ya renewal?" in turns[5] and x["turns"][-1][1]=="public_route"
                and "authority" in turns[10].lower() and "school" in turns[11].lower()
                and all(v in str(x["facts"]) for v in ["Son","Class 11","Class 10","78%","Annual","Family","Education expenses","4,20,000"])
                and "missing" in x["spoken"] and "1,50,000" not in str([x["spoken"],x["facts"],x["visible"]]))
    if not re.search(patterns[i-1],turns[-1],re.I):
        return False
    items = {k:(s,v,f) for k,s,v,f in x["items"]}
    income = items.get("income certificate",("unknown","",None))
    receipt = items.get("admission receipt",("unknown","",None))
    if i in (4,14,31,33):
        return not x["conditions"] and not x["visible"] and not x["facts"] and "78%" not in x["spoken"]
    if i in (1,2,16):
        return income[0]=="expired" and (i==16 or "past expiry" in x["spoken"])
    if i in (3,35):
        return x["route"]=="unknown" and "fresh" in turns[-1].lower()
    if i==23:
        return income[0]=="missing" and "nahi" in turns[-3] and "authority" in turns[-2] and "certificate" in turns[-1]
    if i in (10,11,28,29,30,34):
        return not items
    return {5:bool(x["conditions"]),6:income[0]==receipt[0]=="available",15:income[0]=="missing",
            17:x["route"]=="renewal",18:x["route"]=="fresh",19:not x["conditions"],20:not x["conditions"],
            24:income[0]=="missing" and "unknown" in turns[-1],25:bool(income[2]),
            26:receipt[0]=="missing" and income[0]=="available",27:receipt[1]=="future",
            32:income[0]=="pending"}.get(i,True)


if __name__=="__main__":
    for name in sys.argv[1:]:
        rows = json.loads(Path(name).read_text(encoding="utf8"))
        assert [x["id"] for x in rows]==list(range(41))
        print(Path(name).name,[x["id"] for x in rows if not score(x)])
