"""Tests for the Step 4 API foundation."""

from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_root_endpoint_success() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {
        "application_name": "JanSathi AI",
        "version": "0.1.0",
        "status": "running",
        "documentation_url": "/docs",
    }


def test_health_endpoint_success() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["version"] == "0.1.0"
    assert body["timestamp"].endswith("Z")


def test_supported_languages_endpoint() -> None:
    response = client.get("/api/v1/languages")
    assert response.status_code == 200
    body = response.json()
    assert [language["id"] for language in body["languages"]] == ["hi", "en", "hinglish"]
    assert body["languages"][2]["browser_speech_locale"] is None
    assert body["speech_processing_status"] == "not_operational"


@pytest.mark.parametrize(
    ("language", "message"),
    [
        ("en", "Hello JanSathi"),
        ("hi", "नमस्ते जनसाथी"),
        ("hinglish", "Namaste, mujhe help chahiye"),
    ],
)
def test_chat_returns_mock_response(language: str, message: str) -> None:
    response = client.post("/api/v1/chat", json={"message": message, "language": language})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["language"] == language
    assert body["is_mock"] is True
    assert body["current_stage"] == "mock"
    assert "mock" in body["response"].lower()
    assert UUID(body["session_id"])


@pytest.mark.parametrize("message", ["", "   \t\n"])
def test_empty_or_whitespace_message_is_rejected(message: str) -> None:
    response = client.post("/api/v1/chat", json={"message": message, "language": "en"})
    assert response.status_code == 422


def test_unsupported_language_is_rejected_without_echoing_input() -> None:
    response = client.post(
        "/api/v1/chat", json={"message": "hello", "language": "fr"}
    )
    assert response.status_code == 422
    assert "hello" not in response.text
    assert '"input"' not in response.text


def test_missing_message_is_rejected() -> None:
    response = client.post("/api/v1/chat", json={"language": "en"})
    assert response.status_code == 422


def test_invalid_uuid_is_rejected() -> None:
    response = client.post(
        "/api/v1/chat", json={"message": "hello", "language": "en", "session_id": "not-a-uuid"}
    )
    assert response.status_code == 422


def test_automatic_session_id_generation() -> None:
    response = client.post("/api/v1/chat", json={"message": "hello", "language": "en"})
    assert response.status_code == 200
    assert UUID(response.json()["session_id"])


def test_existing_session_id_is_preserved() -> None:
    session_id = uuid4()
    response = client.post(
        "/api/v1/chat",
        json={"message": "hello", "language": "en", "session_id": str(session_id)},
    )
    assert response.status_code == 200
    assert response.json()["session_id"] == str(session_id)


def test_excessively_long_message_is_rejected() -> None:
    response = client.post(
        "/api/v1/chat", json={"message": "x" * 2001, "language": "en"}
    )
    assert response.status_code == 422


def test_unicode_is_preserved_in_mock_chat_response_context() -> None:
    message = "नमस्ते, सहायता चाहिए 🙂"
    response = client.post("/api/v1/chat", json={"message": message, "language": "hi"})
    assert response.status_code == 200
    assert response.encoding.lower().replace("-", "") == "utf8"
    assert "यह केवल परीक्षण" in response.json()["response"]
