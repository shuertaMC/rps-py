from __future__ import annotations

import json
from pathlib import Path

import pytest
from httpx import Response
from fastapi.testclient import TestClient


def _new_game(client: TestClient) -> str:
    resp = client.post("/games")
    assert resp.status_code == 201
    game_id: str = resp.json()["id"]
    return game_id


def _move(client: TestClient, game_id: str, player: int, choice: str) -> Response:
    return client.post(f"/games/{game_id}/moves", json={"player": player, "choice": choice})


def test_create_game(client: TestClient, storage_path: Path) -> None:
    resp = client.post("/games")
    assert resp.status_code == 201
    body = resp.json()
    assert set(body) == {"id", "player1_move", "player2_move", "status", "winner", "created_at"}
    assert body["player1_move"] is None
    assert body["player2_move"] is None
    assert body["status"] == "waiting"
    assert body["winner"] is None
    assert len(body["id"]) == 16
    assert json.loads(storage_path.read_text())[body["id"]] == body


def test_games_have_unique_ids(client: TestClient) -> None:
    assert _new_game(client) != _new_game(client)


def test_first_move_keeps_game_waiting(client: TestClient) -> None:
    game_id = _new_game(client)
    resp = _move(client, game_id, 1, "rock")
    assert resp.status_code == 200
    body = resp.json()
    assert body["player1_move"] == "rock"
    assert body["player2_move"] is None
    assert body["status"] == "waiting"
    assert body["winner"] is None


def test_player2_can_move_first(client: TestClient) -> None:
    game_id = _new_game(client)
    resp = _move(client, game_id, 2, "paper")
    assert resp.status_code == 200
    assert resp.json()["player2_move"] == "paper"
    assert resp.json()["status"] == "waiting"


@pytest.mark.parametrize(
    ("p1", "p2", "winner"),
    [
        ("rock", "scissors", "player1"),
        ("scissors", "paper", "player1"),
        ("paper", "rock", "player1"),
        ("scissors", "rock", "player2"),
        ("paper", "scissors", "player2"),
        ("rock", "paper", "player2"),
        ("rock", "rock", "draw"),
        ("paper", "paper", "draw"),
        ("scissors", "scissors", "draw"),
    ],
)
def test_outcomes(client: TestClient, p1: str, p2: str, winner: str) -> None:
    game_id = _new_game(client)
    assert _move(client, game_id, 1, p1).status_code == 200
    resp = _move(client, game_id, 2, p2)
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "complete"
    assert body["winner"] == winner
    assert body["player1_move"] == p1
    assert body["player2_move"] == p2


def test_state_persisted_between_requests(client: TestClient, storage_path: Path) -> None:
    game_id = _new_game(client)
    _move(client, game_id, 1, "rock")
    stored = json.loads(storage_path.read_text())[game_id]
    assert stored["player1_move"] == "rock"
    assert stored["status"] == "waiting"


def test_unknown_game_returns_404(client: TestClient) -> None:
    resp = _move(client, "doesnotexist", 1, "rock")
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Game not found"}


def test_invalid_choice_returns_422(client: TestClient) -> None:
    game_id = _new_game(client)
    resp = _move(client, game_id, 1, "lizard")
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Choice must be one of: paper, rock, scissors"}


def test_invalid_player_returns_422(client: TestClient) -> None:
    game_id = _new_game(client)
    resp = _move(client, game_id, 3, "rock")
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Player must be 1 or 2"}


def test_invalid_player_checked_before_game_lookup(client: TestClient) -> None:
    resp = _move(client, "doesnotexist", 0, "rock")
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Player must be 1 or 2"}


def test_duplicate_move_returns_422(client: TestClient) -> None:
    game_id = _new_game(client)
    assert _move(client, game_id, 1, "rock").status_code == 200
    resp = _move(client, game_id, 1, "paper")
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Player 1 has already made a move"}


def test_move_on_complete_game_returns_422(client: TestClient) -> None:
    game_id = _new_game(client)
    _move(client, game_id, 1, "rock")
    _move(client, game_id, 2, "paper")
    resp = _move(client, game_id, 1, "rock")
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Game is already complete"}


def test_malformed_body_returns_422(client: TestClient) -> None:
    game_id = _new_game(client)
    resp = client.post(f"/games/{game_id}/moves", json={"player": "one"})
    assert resp.status_code == 422
    assert isinstance(resp.json()["detail"], list)


def test_non_integer_player_returns_422(client: TestClient) -> None:
    game_id = _new_game(client)
    resp = client.post(f"/games/{game_id}/moves", json={"player": "abc", "choice": "rock"})
    assert resp.status_code == 422


def test_loads_existing_storage_file(client: TestClient, storage_path: Path) -> None:
    storage_path.parent.mkdir(parents=True, exist_ok=True)
    storage_path.write_text(
        json.dumps(
            {
                "abc123": {
                    "id": "abc123",
                    "player1_move": "rock",
                    "player2_move": None,
                    "status": "waiting",
                    "winner": None,
                    "created_at": "2024-01-01T00:00:00+00:00",
                }
            }
        )
    )
    resp = _move(client, "abc123", 2, "scissors")
    assert resp.status_code == 200
    body = resp.json()
    assert body["winner"] == "player1"
    assert body["status"] == "complete"
    assert body["created_at"] == "2024-01-01T00:00:00+00:00"
