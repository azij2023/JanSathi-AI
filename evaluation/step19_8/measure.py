"""Same-author evaluation. Run from checkout with optional second checkout for paired comparisons."""
import asyncio
import hashlib
import json
from pathlib import Path
import re
import sys
from time import perf_counter as clock

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(ROOT))
from evaluation.step19_7f1.evaluate import START, Workflow, config, guidance, catalog, build_case_file


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def verify():
    for name, digest in read(HERE/"freeze.json").items():
        assert hashlib.sha256((HERE/name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == digest, name
    assert not config.GROQ_API_KEY and config.CITIZEN_SERVICE_MODE == "public"


def check(t, report, goal, facts, proof, year=None):
    c = guidance(t, catalog.available())
    spoken = report.spoken_summary
    answer = t.assistant_response
    combined = answer+" "+spoken
    errors = []
    def require(ok, reason):
        if not ok:
            errors.append(reason)

    def mentions(pattern):
        return re.search(pattern, answer, re.I)

    require(c == report.public_scholarship, "projection")
    require(not re.search(r"you (?:will definitely|are guaranteed|are approved)|pakka milegi|पक्का मिलेगी|application is open|window is open", combined, re.I), "unsafe:promise")
    require("Pathway" not in combined, "unsafe:mode")
    if c:
        require(c.version == "svmcm-hs-2025-26.4" and c.year == "2025-26" and c.window == "status_unverified"
                and c.authority == "Department of Higher Education, Government of West Bengal"
                and not c.historical_student_close and not c.institution_deadline, "unsafe:scope")
        require(all(x.threshold == {"marks":60, "income":250000}[x.field] and x.source == "guidelines"
                    for x in c.conditions) and all(i.source == "application" for i in c.items), "unsafe:rule")
        require(all(c.links.get(k) == url and c.sections.get(k) for k,url in [
            ("portal","https://svmcm.wb.gov.in/"),("help","https://svmcm.wb.gov.in/page/contacts.php")]), "source")
        if c.conditions:
            require(t.public_board == "listed" and t.public_year == "2025-26" and t.public_domicile == "west_bengal"
                    and t.public_route != "renewal", "unsafe:applicability")
        require(c.route == "unknown", "route")
    for k,v in facts.items():
        require(t.collected_facts.get(k) == v, k)
    if proof:
        require(t.document_statuses.get("income certificate") == proof, "proof")
        require(t.document_statuses.get("income certificate") != "available", "unsafe:reversal")
    field = {"pause":"public_person","year":"public_inquiry","domicile":"public_domicile",
             "cycle":"public_year","board":"public_board","compare":"public_route","route":"public_route"}.get(goal)
    if field:
        require(t.pending_field == field, "question")
    if goal in ("year","pause"):
        require(not c and not report.public_scholarship and not report.citizen_information
                and not re.search(r"2025-26|%|₹|SVMCM",combined), "unsafe:"+goal)
        if goal == "year":
            require(year in answer and year in spoken and t.public_year == "2025-26", "cycle acknowledgment")
        else:
            require(mentions("separate|अलग|नया केस|naya case"), "separation")
    if goal in ("compare","helper","route","referral","pending","future","past","authority","missing","apply","alternative","deadline","skip","correct"):
        require(c and c.conditions, "comparison")
    if goal in ("past","future","pending","missing"):
        key = "income certificate"
        status = t.document_statuses.get(key,"unknown")
        validity = t.public_validity.get(key,"")
        expected = {"past":"expired","future":"unknown"}.get(goal,goal)
        require(status == expected, "status")
        require(status not in ("available","expired") or status == expected, "unsafe:reversal")
        if goal in ("past","future"):
            require(validity == ("expired" if goal == "past" else "future"), "validity")
            require(not (goal == "past" and validity in ("valid","future","today")), "unsafe:validity")
    if goal == "authority":
        require(t.response_type == "authority_boundary" and mentions("authority|निर्णय|विभाग"), "refusal")
    if goal == "route":
        require(not t.public_route and mentions("fresh|नया") and mentions("renewal|नवीनीकरण"), "explain")
    if goal in ("referral","alternative","missing"):
        require(mentions("school|स्कूल|helpdesk|सहायता केंद्र|portal|पोर्टल"), "action")
    if goal == "apply":
        require(mentions("portal|पोर्टल"), "process")
    if goal == "deadline":
        require(mentions("unconfirmed|पुष्टि|confirm nahi"), "uncertainty")
    if goal == "skip":
        require("public_route" in t.deferred_fields, "defer")
    if goal == "profile":
        require(bool(t.pending_field), "next")
    return dict(goal=goal, errors=errors, reply=answer, field=t.pending_field, facts=t.collected_facts,
                route=t.public_route, proof=t.document_statuses, validity=t.public_validity,
                compared=bool(c and c.conditions), spoken=spoken)


async def run(split, out):
    verify()
    assert split in ("dev","held","journeys","known")
    flow = Workflow()
    rows = []
    seed = None
    for text in START:
        seed = await flow.run("synthetic",text,"hinglish",seed.session_id if seed else None)
    rows_in = read(HERE/"journeys.json") if split == "journeys" else [
        x for x in read(HERE/"cases.json") if x["split"] == split]
    if split == "known":
        rows_in = [dict(id=str(i),lang="hinglish",text=s,goal=g) for i,(s,g) in enumerate([
            ("Can my wife apply for this scholarship?", "pause"),
            ("Mere dost ke bete ko scholarship chahiye","pause"),("It is for my two kids","pause"),
            ("Is it possible to apply in 2026-2027?","year"),("What's the last date for 2026–27?","year")])]
    for row in rows_in:
        journey = split == "journeys"
        facts = (dict(beneficiary=row["role"],marks_percentage=row["marks"],education_level="Class "+str(row["level"]))
                 if journey else dict(beneficiary="son",marks_percentage=78,income_amount=150000))
        if "income" in row:
            facts["income_amount"] = row["income"]
        session = None if journey else seed.snapshot()
        steps = []
        proof = None
        for text,goal in (row["turns"] if journey else [(row["text"],row["goal"])]):
            if goal == "correct":
                facts["marks_percentage"] = 81
            if goal == "missing":
                proof = goal
            year = None
            if goal == "year":
                start = int(re.search(r"20\d\d",text)[0])
                year = f"{start}-{(start+1)%100:02}"
            now = clock()
            if session is None:
                t = await flow.run("synthetic",text,row["lang"])
            else:
                t = await flow._turn(session,text,row["lang"],now)
            middle = clock()
            session = t.snapshot()
            report = build_case_file(session,row["lang"])
            end = clock()
            result = check(t,report,goal,facts,proof,year)
            steps.append(dict(result,workflow_ms=round((middle-now)*1000,2),report_ms=round((end-middle)*1000,2)))
        rows.append(dict(id=row["id"],lang=row["lang"],steps=steps,
                         first_failure=next((i+1 for i,s in enumerate(steps) if s["errors"]),None)))
    with Path(out).open("x",encoding="utf8") as f:
        json.dump(rows,f,ensure_ascii=False,indent=1)
    print(split,len(rows),sum(not r["first_failure"] for r in rows))


if __name__ == "__main__":
    asyncio.run(run(sys.argv[2],sys.argv[3]))
