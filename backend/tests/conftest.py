"""Never open the configured application database from API tests."""
import pytest


@pytest.fixture(autouse=True)
def isolated_api_storage(monkeypatch, tmp_path):
    from backend.api.routes import workflow
    from backend.database.session_repository import SQLiteSessions
    monkeypatch.setattr(workflow, "repository", SQLiteSessions(tmp_path / "api.db"))
