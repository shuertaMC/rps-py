import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BEATS = {"rock": "scissors", "scissors": "paper", "paper": "rock"}
CHOICES = ["rock", "paper", "scissors"]


def _create(client: TestClient) -> str:
    response = client.post("/games")
    assert response.status_code == 201
    game_id: str = response.json()["id"]
    return game_id


def test_create_game(client: TestClient, storage_path: Path) -> None:
    response = client.post("/games")
    assert response.status_code == 201
    body = response.json()
    assert len(body["id"]) == 16
    assert body["player1_move"] is None
    assert body["player2_move"] is None
    assert body["status"] == "waiting"
    assert body["winner"] is None
    assert body["created_at"]
    stored = json.loads(storage_path.read_text())
    assert stored[body["id"]] == body


def test_storage_format_is_indent_4(client: TestClient, storage_path: Path) -> None:
    game_id = _create(client)
    assert storage_path.read_text() == json.dumps(json.loads(storage_path.read_text()), indent=4)
    assert f'\n    "{game_id}": {{\n        "id"' in storage_path.read_text()


def test_first_move_keeps_waiting(client: TestClient) -> None:
    game_id = _create(client)
    response = client.post(f"/games/{game_id}/moves", json={"player": 1, "choice": "rock"})
    assert response.status_code == 200
    body = response.json()
    assert body["player1_move"] == "rock"
    assert body["player2_move"] is None
    assert body["status"] == "waiting"
    assert body["winner"] is None


@pytest.mark.parametrize("p1", CHOICES)
@pytest.mark.parametrize("p2", CHOICES)
def test_all_combinations(client: TestClient, p1: str, p2: str) -> None:
    game_id = _create(client)
    client.post(f"/games/{game_id}/moves", json={"player": 1, "choice": p1})
    response = client.post(f"/games/{game_id}/moves", json={"player": 2, "choice": p2})
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "complete"
    if p1 == p2:
        assert body["winner"] == "draw"
    elif BEATS[p1] == p2:
        assert body["winner"] == "player1"
    else:
        assert body["winner"] == "player2"


def test_player2_can_move_first(client: TestClient) -> None:
    game_id = _create(client)
    response = client.post(f"/games/{game_id}/moves", json={"player": 2, "choice": "paper"})
    assert response.status_code == 200
    assert response.json()["player2_move"] == "paper"


def test_unknown_game_404(client: TestClient) -> None:
    response = client.post("/games/nope/moves", json={"player": 1, "choice": "rock"})
    assert response.status_code == 404
    assert response.json() == {"detail": "Game not found"}


@pytest.mark.parametrize("player", [0, 3, -1])
def test_invalid_player_422(client: TestClient, player: int) -> None:
    game_id = _create(client)
    response = client.post(f"/games/{game_id}/moves", json={"player": player, "choice": "rock"})
    assert response.status_code == 422


def test_invalid_choice_422(client: TestClient) -> None:
    game_id = _create(client)
    response = client.post(f"/games/{game_id}/moves", json={"player": 1, "choice": "lizard"})
    assert response.status_code == 422


def test_duplicate_move_422(client: TestClient) -> None:
    game_id = _create(client)
    client.post(f"/games/{game_id}/moves", json={"player": 1, "choice": "rock"})
    response = client.post(f"/games/{game_id}/moves", json={"player": 1, "choice": "paper"})
    assert response.status_code == 422
    assert response.json() == {"detail": "Player 1 has already made a move"}


def test_completed_game_422(client: TestClient) -> None:
    game_id = _create(client)
    client.post(f"/games/{game_id}/moves", json={"player": 1, "choice": "rock"})
    client.post(f"/games/{game_id}/moves", json={"player": 2, "choice": "paper"})
    response = client.post(f"/games/{game_id}/moves", json={"player": 1, "choice": "rock"})
    assert response.status_code == 422
    assert response.json() == {"detail": "Game is already complete"}


def test_reads_legacy_file(client: TestClient, storage_path: Path) -> None:
    storage_path.parent.mkdir(parents=True)
    legacy = {
        "abc": {
            "id": "abc",
            "player1_move": "rock",
            "player2_move": None,
            "status": "waiting",
            "winner": None,
            "created_at": "2024-01-01T00:00:00+00:00",
        }
    }
    storage_path.write_text(json.dumps(legacy, indent=4))
    response = client.post("/games/abc/moves", json={"player": 2, "choice": "scissors"})
    assert response.status_code == 200
    assert response.json()["winner"] == "player1"
    assert json.loads(storage_path.read_text())["abc"]["status"] == "complete"
