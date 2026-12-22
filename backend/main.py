"""FastAPI application entry point."""

import asyncio
import logging
import sqlite3
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.database.schemas import InvalidProgress, RevisionConflict, SavedUnavailable
from backend.database.migrations import MigrationError
from backend.api.routes import router, workflow
from backend.api import demo
from backend.evaluation.routes import router as evaluation_router
from backend.api.speech_test import router as speech_test_router
from backend.config import APP_DESCRIPTION, APP_NAME, APP_VERSION, CORS_ORIGINS
from backend.intelligence.llm import close_groq_client

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("jansathi.api")

@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    async def sweep_sessions():
        while True:
            await asyncio.sleep(min(60, workflow.memory.timeout))
            workflow.memory.expire()
            demo.workflow.memory.expire()
            if workflow.repository:
                try:
                    await asyncio.to_thread(workflow.repository.expire_sessions)
                except (OSError, sqlite3.Error, MigrationError):
                    logger.warning("Saved session cleanup unavailable")

    sweep = asyncio.create_task(sweep_sessions())
    try:
        yield
    finally:
        sweep.cancel()
        await asyncio.gather(sweep, return_exceptions=True)
        await close_groq_client()


app = FastAPI(
    title=APP_NAME,
    version=APP_VERSION,
    description=APP_DESCRIPTION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(CORS_ORIGINS),
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    expose_headers=["X-Session-Revision"],
    allow_headers=["Content-Type", "Authorization"],
)
app.include_router(router)
app.include_router(evaluation_router)
app.include_router(speech_test_router)
app.include_router(demo.router)


@app.exception_handler(SavedUnavailable)
async def progress_unavailable(request, exc):
    return JSONResponse(status_code=404, content={"detail": "Saved application unavailable."})


@app.exception_handler(InvalidProgress)
@app.exception_handler(RevisionConflict)
async def progress_conflict(request, exc):
    return JSONResponse(status_code=409, content={"detail": "Progress unavailable or changed. Resume again."})


@app.exception_handler(MigrationError)
@app.exception_handler(sqlite3.Error)
async def storage_unavailable(request, exc):
    return JSONResponse(status_code=503, content={"detail": "Storage unavailable."})


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return useful validation locations without reflecting submitted values."""
    del request
    errors = [
        {
            "location": [str(part) for part in error.get("loc", ())],
            "message": error.get("msg", "Invalid value."),
            "type": error.get("type", "value_error"),
        }
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": "Request validation failed.", "errors": errors})


@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Hide internal exception details from clients and avoid logging request data."""
    del request
    logger.error("Unhandled API exception (type=%s)", type(exc).__name__)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal error occurred."},
    )
