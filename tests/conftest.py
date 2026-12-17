from __future__ import annotations

from pathlib import Path
from typing import Iterator

import pytest
from fastapi.testclient import TestClient

from app import service
from main import app


@pytest.fixture()
def storage_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "data" / "games.json"
    monkeypatch.setattr(service, "_STORAGE_PATH", path)
    return path


@pytest.fixture()
def client(storage_path: Path) -> Iterator[TestClient]:
    with TestClient(app) as c:
        yield c
