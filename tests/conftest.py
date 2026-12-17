from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import service
from main import app


@pytest.fixture(autouse=True)
def _tmp_storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "games.json"
    monkeypatch.setattr(service, "_STORAGE_PATH", path)
    return path


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
