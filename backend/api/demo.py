"""Loopback-only, ephemeral fictional journey. Never bind a public session or database."""
from hashlib import sha256
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import StringConstraints

from backend import config
from backend.knowledge import graph_queries as graph
from backend.knowledge.graph_builder import _shared
from backend.knowledge.loader import KnowledgeUnavailableError
from backend.policy.schemas import Record
from backend.reports.schemas import CaseFile, Evidence
from backend.reports.service import get_case_report
from backend.reports.summaries import build_spoken_summary
from backend.workflow.memory import SessionUnavailable
from backend.workflow.service import Workflow
from backend.workflow.state import Language
from backend.workflow.suggestions import Selection, Expected, StaleChoice, expected

BASE = "/api/v1/demo"
COOKIE = "jansathi_demo_owner"
workflow = Workflow(development=True, interactive=True)
router = APIRouter(include_in_schema=False)


def permitted(request):
    return bool(config.APP_ENV == "development" and config.DEMO_JOURNEY_ENABLED
                and config.KNOWLEDGE_MODE == "demo" and not config.KNOWLEDGE_PACK_PATH
                and request.client and request.client.host in {"127.0.0.1", "::1"}
                and request.url.hostname in {"127.0.0.1", "localhost", "::1"}
                and request.headers.get("origin") in {None, *config.CORS_ORIGINS, str(request.base_url).rstrip("/")}
                and request.headers.get("sec-fetch-site") != "cross-site")


@router.get("/api/v1/features")
def features(request: Request, response: Response) -> dict[str, bool]:
    response.headers["Cache-Control"] = "no-store"
    return {"interactive_demo": permitted(request)}


def guard(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if not permitted(request):
        raise HTTPException(404, "Unavailable")
    try:
        meta = _shared().graph
        if not (meta["fictional"] and meta["knowledge_mode"] == "demo" and meta["approval_status"] == "demo_only"):
            raise KnowledgeUnavailableError
    except (ValueError, OSError, KnowledgeUnavailableError):
        raise HTTPException(503, "Fictional guide unavailable") from None


demo = APIRouter(prefix=BASE, dependencies=[Depends(guard)])


class SessionRef(Record):
    session_id: UUID


class View(SessionRef):
    language: Language


class Message(View):
    selection: Selection | None = None
    message: Annotated[str, StringConstraints(min_length=1, max_length=2000, strip_whitespace=True)]


class Candidate(Record):
    service_id: str
    name: str
    sources: list[str]


class Journey(Record):
    knowledge_mode: Literal["demo"] = "demo"
    processing_route: Literal["deterministic", "contextual", "local_fallback"]
    current_stage: str
    completed_stages: list[str]
    candidates: list[Candidate]
    candidate_evidence: list[Evidence]
    retrieval_methods: list[str]
    linked_rules: dict[str, list[str]]
    pending_confirmations: list[str]
    pending_field: str
    question: str
    report_available: bool
    # The Step 17 projection owns facts, selected service, readiness, actions and evidence.
    report: CaseFile


class Reply(View):
    expected_answer: Expected | None = None
    response: str
    journey: Journey


def owner(request, response=None):
    token = request.cookies.get(COOKIE, "")
    try:
        if UUID(token).version != 4:
            raise ValueError
    except ValueError:
        if response is None:
            raise HTTPException(404, "Demo session unavailable") from None
        token = str(uuid4())
        response.set_cookie(COOKIE, token, path=BASE, httponly=True, samesite="strict",
                            secure=request.url.scheme == "https")
    return sha256(("demo:" + token).encode()).hexdigest()


@demo.post("/start")
async def start(request: Request, response: Response) -> SessionRef:
    try:
        async with workflow.memory.transaction(owner(request, response), None) as entry:
            return SessionRef(session_id=entry.state.session_id)
    except SessionUnavailable:
        raise HTTPException(503, "Demo busy") from None


def bound(request, ref):
    key = owner(request)
    workflow.memory.expire()
    entry = workflow.memory.entries.get(ref.session_id)
    if not entry or entry.owner != key:
        raise HTTPException(404, "Demo session unavailable")
    return key, entry


@demo.post("/reset", status_code=204)
async def reset(request: Request, ref: SessionRef):
    key, _ = bound(request, ref)
    workflow.memory.reset(key, ref.session_id)


def candidates(state, language):
    choices, sources = [], {}
    for sid in state.candidate_service_ids:
        service = graph.get_node_summary("service", sid)
        ids = set()
        targets = [("service", sid)]
        targets += [("requirement", r["requirement_id"]) for r in graph.get_service_requirements(sid)]
        targets += [("rule", r["rule_id"]) for r in graph.get_service_rules(sid)]
        for kind, target in targets:
            trace = graph.trace_evidence(sid, kind, target)
            if (not service or trace["status"] != "available" or not trace["fictional"]
                    or trace["knowledge_version"] != state.knowledge_pack_version
                    or trace["knowledge_pack_id"] != state.knowledge_pack_id):
                raise HTTPException(503, "Pathway evidence unavailable")
            for source in trace["sources"]:
                if (not source["fictional"] or source["approval_status"] != "demo_only"
                        or source["knowledge_version"] != state.knowledge_pack_version or not source["original_text"]):
                    raise HTTPException(503, "Source unavailable")
                source_id = source["source_id"]
                ids.add(source_id)
                if source_id not in sources:
                    sources[source_id] = Evidence(reference=f"C{len(sources)+1}",
                        **{k: source[k] for k in Evidence.model_fields if k != "reference"})
        choices.append(Candidate(service_id=sid, name=service["service_name"]["hi" if language == "hi" else "en"],
                                 sources=sorted(ids)))
    return choices, list(sources.values())


def stage(turn):
    if turn.response_type in {"authority_boundary", "unsupported_request", "human_referral",
                              "knowledge_unavailable", "greeting"}:
        return turn.response_type
    if turn.confirmation_fields or turn.pending_field == "exam_context":
        return "confirmation"
    if turn.pending_field.startswith("document:"):
        return "document_assessment"
    if turn.pending_question and not turn.selected_service_id and turn.candidate_service_ids:
        return "pathway_comparison"
    return turn.current_stage


async def project(key, entry, ref, turn_id):
    state = entry.state
    report = await get_case_report(workflow, key, ref.session_id, ref.language)
    if state is not entry.state or turn_id != report.metadata.report_revision:
        raise HTTPException(409, "Demo changed. Reopen the report.")
    if not report.metadata.fictional or (state.selected_service_id and not report.metadata.service_id):
        raise HTTPException(503, "Assessment evidence unavailable")
    choices, evidence = candidates(state, ref.language)
    if not state.selected_service_id and not choices:
        report.limitation = {
            "en": "No supported pathway selected. Requirements and readiness remain unassessed.",
            "hi": "कोई समर्थित मार्ग नहीं चुना गया। शर्तों और तैयारी का आकलन नहीं हुआ है।",
            "hinglish": "Koi supported pathway select nahi hua. Requirements aur readiness ka assessment baaki hai.",
        }[ref.language]
        report.spoken_summary = build_spoken_summary(report)
    elif not state.selected_service_id:
        prompt = {"en": "Candidate pathways only. No pathway has been selected.",
                  "hi": "ये संभावित मार्ग हैं। अभी कोई मार्ग नहीं चुना गया है।",
                  "hinglish": "Ye possible pathways hain. Abhi koi pathway select nahi hua."}
        report.limitation = prompt[ref.language] + " " + " / ".join(c.name for c in choices)
        report.spoken_summary = build_spoken_summary(report)
    return report, choices, evidence


@demo.post("/report")
async def report(request: Request, ref: View) -> CaseFile:
    key, entry = bound(request, ref)
    case, _, _ = await project(key, entry, ref, entry.state.turn_id)
    return case


@demo.post("/chat")
async def chat(request: Request, message: Message) -> Reply:
    key, entry = bound(request, message)
    try:
        turn = await workflow.run(key, message.message, message.language, message.session_id,
                                  selection=message.selection)
    except StaleChoice:
        raise HTTPException(409, "Question changed") from None
    except SessionUnavailable:
        raise HTTPException(404, "Demo session unavailable") from None
    case, choices, evidence = await project(key, entry, message, turn.turn_id)
    route = "contextual" if turn.processing_route == "contextual" else "deterministic"
    if turn.error or (turn.discovery_methods and "semantic" not in turn.discovery_methods):
        route = "local_fallback"
    journey = Journey(processing_route=route, current_stage=stage(turn),
        completed_stages=sorted(turn.completed_stages), candidates=choices, candidate_evidence=evidence,
        retrieval_methods=turn.discovery_methods,
        linked_rules={r.requirement_id: r.rule_ids for r in turn.requirement_assessments},
        pending_confirmations=["marks_percentage"] if turn.pending_field == "exam_context" else turn.confirmation_fields,
        pending_field=turn.pending_field,
        question=turn.pending_question, report_available=True, report=case)
    return Reply(expected_answer=expected(turn), session_id=turn.session_id, language=message.language, response=turn.assistant_response, journey=journey)


router.include_router(demo)
