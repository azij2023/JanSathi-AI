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

# Knowledge is loaded only by explicit knowledge APIs. The chat route does not
# read the demonstration pack, so fictional content cannot become guidance.
KNOWLEDGE_MODE = os.getenv("KNOWLEDGE_MODE", "demo").strip().casefold()
KNOWLEDGE_PACK_PATH = os.getenv("KNOWLEDGE_PACK_PATH", "").strip() or None
CITIZEN_SERVICE_MODE = os.getenv("CITIZEN_SERVICE_MODE", "competition").strip().casefold()
APP_ENV = os.getenv("APP_ENV", "production").strip().casefold()
DEMO_JOURNEY_ENABLED = os.getenv("DEMO_JOURNEY_ENABLED", "").strip().lower() in {"true", "1", "yes"}
EVALUATION_ENABLED = os.getenv("EVALUATION_ENABLED", "").strip().lower() in {"true", "1", "yes"}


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
TEMP_SESSION_TIMEOUT_MINUTES = _positive_int("TEMP_SESSION_TIMEOUT_MINUTES", 30)
SESSION_TIMEOUT_SECONDS = (_positive_int("SESSION_TIMEOUT_SECONDS", 1800)
                           if not os.getenv("TEMP_SESSION_TIMEOUT_MINUTES") else TEMP_SESSION_TIMEOUT_MINUTES * 60)
PERSISTENCE_ENABLED = os.getenv("PERSISTENCE_ENABLED", "true").strip().lower() in {"true", "1", "yes"}
SAVED_SESSION_RETENTION_DAYS = _positive_int("SAVED_SESSION_RETENTION_DAYS", 7)
DATABASE_BUSY_TIMEOUT_MS = _positive_int("DATABASE_BUSY_TIMEOUT_MS", 5000)
ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = (ROOT / (os.getenv("DATABASE_PATH", "").strip() or "backend/data/jansathi.db")).resolve()
if DATABASE_PATH.is_relative_to(ROOT / "frontend"):
    raise ValueError("Database must be outside the frontend")
SESSION_MAX_COUNT = _positive_int("SESSION_MAX_COUNT", 256)
WORKFLOW_TOP_K = _positive_int("WORKFLOW_TOP_K", 3)
GROQ_MAX_COMPLETION_TOKENS = _positive_int("GROQ_MAX_COMPLETION_TOKENS", 1024)
_reasoning_effort = os.getenv("GROQ_REASONING_EFFORT", "low").strip().casefold()
GROQ_REASONING_EFFORT = _reasoning_effort if _reasoning_effort in {"low", "medium", "high"} else None

def whisper_model(value: str) -> str:
    size = value.strip().casefold()
    return size if size in {"tiny", "base", "small"} else "base"


WHISPER_MODEL = whisper_model(os.getenv("WHISPER_MODEL", "base"))
WHISPER_FALLBACK_BASE = os.getenv("WHISPER_FALLBACK_BASE", "true").strip().lower() in {"1", "yes", "true"}
WHISPER_SMALL_HINDI_RETRY = os.getenv("WHISPER_SMALL_HINDI_RETRY", "").strip().lower() in {"1", "yes", "true"}
INDIC_SPEECH_ENABLED = os.getenv("INDIC_SPEECH_ENABLED", "").strip().lower() in {"1", "yes", "true"}
INDIAN_SPEECH_ROUTING = os.getenv("INDIAN_SPEECH_ROUTING", "").strip().lower() in {"1", "yes", "true"}
VOSK_HINDI_LAB = os.getenv("VOSK_HINDI_LAB", "").strip().lower() in {"1","yes","true"}
SPEECH_TEST_ENABLED = os.getenv("SPEECH_TEST_ENABLED", "").strip().lower() in {"1", "yes", "true"}
WHISPER_DEVICE = "cpu"
WHISPER_COMPUTE_TYPE = "int8"
WHISPER_MAX_AUDIO_SECONDS = _positive_float("WHISPER_MAX_AUDIO_SECONDS", 30.0)
WHISPER_MAX_FILE_MB = _positive_float("WHISPER_MAX_FILE_MB", 5.0)
WHISPER_MAX_FILE_BYTES = int(WHISPER_MAX_FILE_MB * 1024 * 1024)
WHISPER_CPU_THREADS = min(_positive_int("WHISPER_CPU_THREADS", 4), os.cpu_count() or 4)
WHISPER_MAX_CONCURRENT = _positive_int("WHISPER_MAX_CONCURRENT", 1)
WHISPER_TIMEOUT_SECONDS = _positive_float("WHISPER_TIMEOUT_SECONDS", 90.0)

# Explicit development experiment. Invalid or absent limits disable dispatch.
CITIZEN_INTELLIGENCE_MODE = os.getenv("CITIZEN_INTELLIGENCE_MODE", "local")
GROQ_FREE_VERIFIED = os.getenv("GROQ_FREE_VERIFIED", "") == "yes"
GROQ_FREE_ATTEMPTS = _positive_int("GROQ_FREE_ATTEMPTS", 0)
GROQ_FREE_TOKENS = _positive_int("GROQ_FREE_TOKENS", 0)
GROQ_FREE_RPM = _positive_int("GROQ_FREE_RPM", 0)
GROQ_FREE_TPM = _positive_int("GROQ_FREE_TPM", 0)
