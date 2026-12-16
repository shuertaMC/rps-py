from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import service


def _new_game(client: TestClient) -> str:
    resp = client.post("/games")
    assert resp.status_code == 201
    game_id: str = resp.json()["id"]
    return game_id


def test_create_game(client: TestClient) -> None:
    resp = client.post("/games")
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "waiting"
    assert body["player1_move"] is None
    assert body["player2_move"] is None
    assert body["winner"] is None
    assert set(body) == {"id", "player1_move", "player2_move", "status", "winner", "created_at"}


def test_moves_complete_game(client: TestClient) -> None:
    gid = _new_game(client)
    r1 = client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "rock"})
    assert r1.status_code == 200
    assert r1.json()["status"] == "waiting"
    r2 = client.post(f"/games/{gid}/moves", json={"player": 2, "choice": "scissors"})
    assert r2.status_code == 200
    assert r2.json()["status"] == "complete"
    assert r2.json()["winner"] == "player1"


def test_unknown_game_404(client: TestClient) -> None:
    resp = client.post("/games/missing/moves", json={"player": 1, "choice": "rock"})
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Game not found"}


def test_invalid_player_422(client: TestClient) -> None:
    gid = _new_game(client)
    resp = client.post(f"/games/{gid}/moves", json={"player": 3, "choice": "rock"})
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Player must be 1 or 2"}


def test_invalid_choice_422(client: TestClient) -> None:
    gid = _new_game(client)
    resp = client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "lizard"})
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Choice must be one of: paper, rock, scissors"}


def test_repeated_and_completed_422(client: TestClient) -> None:
    gid = _new_game(client)
    client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "rock"})
    dup = client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "rock"})
    assert dup.status_code == 422
    assert dup.json() == {"detail": "Player 1 has already made a move"}
    client.post(f"/games/{gid}/moves", json={"player": 2, "choice": "rock"})
    done = client.post(f"/games/{gid}/moves", json={"player": 2, "choice": "rock"})
    assert done.status_code == 422
    assert done.json() == {"detail": "Game is already complete"}


def test_schema_validation_422(client: TestClient) -> None:
    gid = _new_game(client)
    resp = client.post(f"/games/{gid}/moves", json={"player": "x", "choice": "rock"})
    assert resp.status_code == 422
    assert isinstance(resp.json()["detail"], list)


def test_unexpected_error_500(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(service, "make_move", boom)
    resp = client.post("/games/abc/moves", json={"player": 1, "choice": "rock"})
    assert resp.status_code == 500
    assert resp.json() == {"detail": "An unexpected error occurred"}
