import pytest
from fastapi.testclient import TestClient

from app import service


def test_create_game(client: TestClient) -> None:
    r = client.post("/games")
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "waiting"
    assert body["player1_move"] is None
    assert body["player2_move"] is None
    assert body["winner"] is None
    assert len(body["id"]) == 16
    assert set(body) == {"id", "player1_move", "player2_move", "status", "winner", "created_at"}


def test_full_flow(client: TestClient) -> None:
    gid = client.post("/games").json()["id"]
    r1 = client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "paper"})
    assert r1.status_code == 200
    assert r1.json()["status"] == "waiting"
    r2 = client.post(f"/games/{gid}/moves", json={"player": 2, "choice": "rock"})
    assert r2.status_code == 200
    assert r2.json()["status"] == "complete"
    assert r2.json()["winner"] == "player1"


def test_unknown_game_404(client: TestClient) -> None:
    r = client.post("/games/missing/moves", json={"player": 1, "choice": "rock"})
    assert r.status_code == 404
    assert r.json() == {"detail": "Game not found"}


def test_invalid_choice_422(client: TestClient) -> None:
    gid = client.post("/games").json()["id"]
    r = client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "lizard"})
    assert r.status_code == 422
    assert r.json() == {"detail": "Choice must be one of: paper, rock, scissors"}


def test_invalid_player_422(client: TestClient) -> None:
    gid = client.post("/games").json()["id"]
    r = client.post(f"/games/{gid}/moves", json={"player": 5, "choice": "rock"})
    assert r.status_code == 422
    assert r.json() == {"detail": "Player must be 1 or 2"}


def test_repeated_move_422(client: TestClient) -> None:
    gid = client.post("/games").json()["id"]
    client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "rock"})
    r = client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "rock"})
    assert r.status_code == 422
    assert r.json() == {"detail": "Player 1 has already made a move"}


def test_schema_validation_422(client: TestClient) -> None:
    gid = client.post("/games").json()["id"]
    r = client.post(f"/games/{gid}/moves", json={"player": "x"})
    assert r.status_code == 422
    assert isinstance(r.json()["detail"], list)


def test_unexpected_error_500(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*_: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(service, "make_move", boom)
    r = client.post("/games/abc/moves", json={"player": 1, "choice": "rock"})
    assert r.status_code == 500
    assert r.json() == {"detail": "An unexpected error occurred"}
