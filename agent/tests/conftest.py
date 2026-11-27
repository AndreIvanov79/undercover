import pytest
from fastapi.testclient import TestClient

from agent import main, tools
from backend.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """The real backend on a fresh database, in place of the one over HTTP."""
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "test.db"))
    for module in (main, tools):
        monkeypatch.setattr(module, "backend", lambda: TestClient(app))
    with TestClient(app) as client:
        yield client
