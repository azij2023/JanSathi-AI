"""Application settings and environment loading."""

from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent / ".env")

APP_NAME = "JanSathi AI"
APP_VERSION = "0.1.0"
APP_DESCRIPTION = "Voice-first multilingual citizen service assistant for EY Techathon 7.0."
CORS_ORIGINS = (
    "http://localhost:5173",
    "http://127.0.0.1:5173",
)
