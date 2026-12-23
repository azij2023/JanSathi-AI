"""No request takes a session, prompt, file name or knowledge mode."""
from functools import lru_cache

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, TypeAdapter
from typing import Literal

from backend import config
from backend.knowledge.graph_builder import _shared
from backend.knowledge.loader import KnowledgeUnavailableError
from . import catalog
from .benchmarks import artifact, metrics
from .failures import failures
from .schemas import Details, Evidence, Failure, Graph, Identifier, Metric, NodeKey, Recording, Scenario


def access(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    if (not config.EVALUATION_ENABLED or config.KNOWLEDGE_MODE != "demo" or config.KNOWLEDGE_PACK_PATH
            or not request.client or request.client.host not in {"127.0.0.1", "::1"}
            or request.url.hostname not in {"127.0.0.1", "localhost", "::1"}
            or request.headers.get("origin") not in {None, *config.CORS_ORIGINS, str(request.base_url).rstrip("/")}):
        raise HTTPException(404, "Evaluation unavailable")
    try:
        meta = _shared().graph
    except (OSError, ValueError, KnowledgeUnavailableError):
        raise HTTPException(503, "Demonstration pack unavailable") from None
    if not (meta["fictional"] and meta["knowledge_mode"] == "demo" and meta["approval_status"] == "demo_only"):
        raise HTTPException(404, "Evaluation unavailable")


router = APIRouter(prefix="/api/v1/evaluation", dependencies=[Depends(access)], tags=["Development evaluation"])


@router.get("/overview")
def overview() -> list[Metric]:
    return metrics(overview=True)


@router.get("/benchmarks")
def benchmarks() -> list[Metric]:
    return metrics()


@router.get("/public-scholarship")
def public_scholarship():
    result = artifact("step19_7f_results")
    if not isinstance(result, dict):
        raise HTTPException(503, "Public scholarship measurements unavailable")
    return result


class SpeechSeries(BaseModel):
    model: Literal["base", "small", "vosk_hi", "indic_hi", "indic_hi_rnnt", "indic_multi", "indic_multi_rnnt"]
    source: Literal["synthetic", "human", "control", "all"]
    language: Literal["hi", "en", "hinglish", "none"]
    mode: Literal["hi", "en", "auto"]
    condition: str
    count: int
    warm: int
    median_ms: float | None
    p95_ms: float | None
    rtf: float | None
    rates: dict[str, tuple[int, int, float | None]]


class SpeechSummary(BaseModel):
    hardware: str
    startup: dict[str, dict[str, float]]
    recommendation: Literal["base", "small"]
    groups: list[SpeechSeries]


@router.get("/speech")
def speech() -> SpeechSummary:
    try:
        return SpeechSummary.model_validate(artifact("step19_6_results"))
    except ValueError:
        raise HTTPException(503, "Speech measurements unavailable") from None


@router.get("/indian-speech")
def indian_speech() -> SpeechSummary:
    try:
        summary = SpeechSummary.model_validate(artifact("step19_7b_paired"))
        earlier = SpeechSummary.model_validate(artifact("step19_7b_results"))
        # English, automatic detection and stress controls remain the earlier paired trials.
        summary.groups.extend(g for g in earlier.groups if g.language == "en" or g.mode == "auto"
                              or g.condition not in {"clean", "held", "development"})
        return summary
    except ValueError:
        raise HTTPException(503, "Indian speech measurements unavailable") from None


@router.get("/failures")
def history() -> list[Failure]:
    try:
        return failures()
    except (KeyError, ValueError, AttributeError, TypeError):
        raise HTTPException(503, "Failure records unavailable") from None


@lru_cache(maxsize=1)
def recordings():
    try:
        items = TypeAdapter(list[Recording]).validate_python(artifact("step18_traces"))
        if any(item.version != _shared().graph["knowledge_version"] for item in items):
            raise ValueError("Pack version changed")
        return items
    except ValueError:
        raise HTTPException(503, "Recordings unavailable") from None


@router.get("/scenarios")
def scenarios() -> list[Scenario]:
    return [Scenario(**{k: getattr(r, k) for k in Scenario.model_fields}) for r in recordings()]


@router.get("/scenarios/{scenario_id}")
def scenario(scenario_id: Identifier) -> Recording:
    for recording in recordings():
        if recording.id == scenario_id:
            return recording
    raise HTTPException(404, "Unknown scenario")


@router.get("/graph")
def graph(service: Identifier | None = None) -> Graph:
    return catalog.pathway(service)


@router.get("/graph/nodes/{node_id}")
def details(node_id: NodeKey, service: Identifier) -> Details:
    return catalog.details(service, node_id)


@router.get("/evidence")
def sources(service: Identifier | None = None, q: str = Query("", max_length=100)) -> list[Evidence]:
    return catalog.evidence(service, query=q)


@router.get("/evidence/{source_id}")
def source(source_id: Identifier) -> Evidence:
    if rows := catalog.evidence(source=source_id):
        return rows[0]
    raise HTTPException(404, "Unknown source")


class ContextRun(BaseModel):
    groups: dict[str, dict[str, tuple[int, int]]]
    failures: list[str]
    cold_ms: float
    warm_ms: float
    p95_ms: float


@router.get("/context")
def context_results() -> dict[str, ContextRun]:
    try:
        return {key: ContextRun.model_validate(artifact("step19_7c_" + key))
                for key in ("before", "results", "revised")}
    except ValueError:
        raise HTTPException(503, "Context measurements unavailable") from None


@router.get("/recovery")
def recovery_results() -> dict:
    try:
        runs = {key: artifact("step19_7d_" + key)["summary"]
                for key in ("before", "results", "journeys")}
        runs["audio"] = artifact("step19_7d_audio")["metrics"]
        return runs
    except (KeyError, TypeError):
        raise HTTPException(503, "Recovery measurements unavailable") from None


@router.get("/parity")
def parity_results() -> dict:
    if config.APP_ENV != "development":
        raise HTTPException(404, "Evaluation unavailable")
    try:
        runs = {key: artifact("step19_7e_" + key)["summary"]
                for key in ("baseline", "results", "journeys")}
        restart = artifact("step19_7e_restart")
        runs["startup_ms"] = restart["startup_ms"]
        runs["warm_ms"] = artifact("step19_7e_trace")["warm_median_ms"]
        checks = [artifact("step19_7e_" + key) for key in ("before", "chrome", "edge")]
        runs["browser"] = [
            {"turns_ms": [r["ms"] for r in run["turns"]],
             "fields": len(run["initial"]["facts"]),
             "printed": len(run["initial"]["pdf_values"]),
             "pdf_ms": run["initial"]["pdf_ms"]}
            for run in checks]
        return runs
    except (KeyError, TypeError):
        raise HTTPException(503, "Citizen measurements unavailable") from None
