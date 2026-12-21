"""Application settings and environment loading."""

from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

APP_NAME = "JanSathi AI"
APP_VERSION = "0.1.0"
APP_DESCRIPTION = "Voice-first multilingual citizen service assistant for EY Techathon 7.0."
CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip() or None
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip() or "openai/gpt-oss-20b"


def _positive_float(name: str, default: float) -> float:
    try:
        value = float(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default
    return value if value > 0 else default


def _positive_int(name: str, default: int) -> int:
    try:
        value = int(os.getenv(name, str(default)))
    except (TypeError, ValueError):
        return default
    return value if value > 0 else default


GROQ_TIMEOUT_SECONDS = _positive_float("GROQ_TIMEOUT_SECONDS", 20.0)
GROQ_MAX_COMPLETION_TOKENS = _positive_int("GROQ_MAX_COMPLETION_TOKENS", 1024)
_reasoning_effort = os.getenv("GROQ_REASONING_EFFORT", "low").strip().casefold()
GROQ_REASONING_EFFORT = _reasoning_effort if _reasoning_effort in {"low", "medium", "high"} else None
