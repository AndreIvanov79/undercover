import pytest
from fastapi.testclient import TestClient

from backend.main import app


@pytest.fixture
def database(tmp_path, monkeypatch):
    monkeypatch.setenv("UNDERCOVER_DB", str(tmp_path / "test.db"))


@pytest.fixture
def client(database):
    with TestClient(app) as client:
        yield client
