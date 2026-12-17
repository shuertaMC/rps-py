import pytest
from fastapi.testclient import TestClient

from app import service


def test_create_game(client: TestClient) -> None:
    resp = client.post("/games")
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "waiting"
    assert body["winner"] is None


def test_full_game(client: TestClient) -> None:
    gid = client.post("/games").json()["id"]
    client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "paper"})
    resp = client.post(f"/games/{gid}/moves", json={"player": 2, "choice": "rock"})
    assert resp.status_code == 200
    assert resp.json()["winner"] == "player1"


def test_unknown_game_404(client: TestClient) -> None:
    resp = client.post("/games/missing/moves", json={"player": 1, "choice": "rock"})
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Game not found"}


def test_invalid_choice_422(client: TestClient) -> None:
    gid = client.post("/games").json()["id"]
    resp = client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "lizard"})
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Choice must be one of: paper, rock, scissors"}


def test_unexpected_error_500(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(service, "make_move", boom)
    resp = client.post("/games/x/moves", json={"player": 1, "choice": "rock"})
    assert resp.status_code == 500
    assert resp.json() == {"detail": "An unexpected error occurred"}
