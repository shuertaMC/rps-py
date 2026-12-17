from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.settings import Settings, get_settings
from main import app


@pytest.fixture
def storage_path(tmp_path: Path) -> Path:
    return tmp_path / "data" / "games.json"


@pytest.fixture
def client(storage_path: Path) -> Iterator[TestClient]:
    app.dependency_overrides[get_settings] = lambda: Settings(storage_path=storage_path)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
