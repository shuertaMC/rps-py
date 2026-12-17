from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from rps.api.deps import get_service
from rps.main import app, create_app
from rps.service import GameService
from tests.conftest import FakeRepository


def test_module_level_app() -> None:
    assert app.title == "Rock Paper Scissors API"


def test_health(api_client: TestClient) -> None:
    resp = api_client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_create_and_play(api_client: TestClient, repo: FakeRepository) -> None:
    created = api_client.post("/games")
    assert created.status_code == 201
    gid = created.json()["id"]
    assert gid in repo.games
    api_client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "paper"})
    done = api_client.post(f"/games/{gid}/moves", json={"player": 2, "choice": "rock"})
    assert done.status_code == 200
    assert done.json()["winner"] == "player1"
    assert done.json()["status"] == "complete"


def test_not_found_maps_to_404(api_client: TestClient) -> None:
    resp = api_client.post("/games/zzz/moves", json={"player": 1, "choice": "rock"})
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Game not found"}


@pytest.mark.parametrize(
    ("payload", "detail"),
    [
        ({"player": 4, "choice": "rock"}, "Player must be 1 or 2"),
        (
            {"player": 1, "choice": "x"},
            "Choice must be one of: paper, rock, scissors",
        ),
    ],
)
def test_domain_errors_map_to_422(
    api_client: TestClient, payload: dict[str, object], detail: str
) -> None:
    gid = api_client.post("/games").json()["id"]
    resp = api_client.post(f"/games/{gid}/moves", json=payload)
    assert resp.status_code == 422
    assert resp.json() == {"detail": detail}


def test_request_schema_error_is_422(api_client: TestClient) -> None:
    resp = api_client.post("/games/x/moves", json={"player": "a"})
    assert resp.status_code == 422


def test_unexpected_error_maps_to_500() -> None:
    class Broken(GameService):
        def __init__(self) -> None:
            super().__init__(FakeRepository())

        def create_game(self) -> None:  # type: ignore[override]
            raise RuntimeError("boom")

    application = create_app()
    application.dependency_overrides[get_service] = Broken
    with TestClient(application, raise_server_exceptions=False) as client:
        resp = client.post("/games")
    assert resp.status_code == 500
    assert resp.json() == {"detail": "An unexpected error occurred"}
