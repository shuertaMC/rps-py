import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from .conftest import read_storage

OUTCOMES = [
    ("rock", "rock", "draw"),
    ("paper", "paper", "draw"),
    ("scissors", "scissors", "draw"),
    ("rock", "scissors", "player1"),
    ("scissors", "paper", "player1"),
    ("paper", "rock", "player1"),
    ("scissors", "rock", "player2"),
    ("paper", "scissors", "player2"),
    ("rock", "paper", "player2"),
]


def move(client: TestClient, gid: str, player: int, choice: str):  # type: ignore[no-untyped-def]
    return client.post(f"/games/{gid}/moves", json={"player": player, "choice": choice})


def test_create_game(client: TestClient, storage_path: Path) -> None:
    response = client.post("/games")
    assert response.status_code == 201
    body = response.json()
    assert set(body) == {
        "id", "player1_move", "player2_move", "status", "winner", "created_at"
    }
    assert len(body["id"]) == 16
    assert body["player1_move"] is None
    assert body["player2_move"] is None
    assert body["status"] == "waiting"
    assert body["winner"] is None
    assert storage_path.exists()
    assert body["id"] in read_storage(storage_path)


def test_storage_format_indent_4(client: TestClient, storage_path: Path) -> None:
    client.post("/games")
    text = storage_path.read_text()
    assert text == json.dumps(json.loads(text), indent=4)


def test_first_move(client: TestClient, game_id: str) -> None:
    response = move(client, game_id, 1, "rock")
    assert response.status_code == 200
    body = response.json()
    assert body["player1_move"] == "rock"
    assert body["player2_move"] is None
    assert body["status"] == "waiting"
    assert body["winner"] is None


def test_second_player_first(client: TestClient, game_id: str) -> None:
    body = move(client, game_id, 2, "paper").json()
    assert body["player2_move"] == "paper"
    assert body["player1_move"] is None
    assert body["status"] == "waiting"


@pytest.mark.parametrize(("p1", "p2", "winner"), OUTCOMES)
def test_winner_outcomes(
    client: TestClient, storage_path: Path, game_id: str, p1: str, p2: str, winner: str
) -> None:
    assert move(client, game_id, 1, p1).status_code == 200
    response = move(client, game_id, 2, p2)
    assert response.status_code == 200
    body = response.json()
    assert body["winner"] == winner
    assert body["status"] == "complete"
    stored = read_storage(storage_path)[game_id]
    assert stored["winner"] == winner
    assert stored["status"] == "complete"


@pytest.mark.parametrize("player", [0, 3, -1])
def test_invalid_player(client: TestClient, game_id: str, player: int) -> None:
    response = move(client, game_id, player, "rock")
    assert response.status_code == 422
    assert response.json()["detail"] == "Player must be 1 or 2"


def test_invalid_choice(client: TestClient, game_id: str) -> None:
    response = move(client, game_id, 1, "lizard")
    assert response.status_code == 422
    assert response.json()["detail"] == "Choice must be one of: paper, rock, scissors"


def test_unknown_game(client: TestClient) -> None:
    response = move(client, "nope", 1, "rock")
    assert response.status_code == 404
    assert response.json()["detail"] == "Game not found"


def test_duplicate_move(client: TestClient, game_id: str) -> None:
    move(client, game_id, 1, "rock")
    response = move(client, game_id, 1, "paper")
    assert response.status_code == 422
    assert response.json()["detail"] == "Player 1 has already made a move"


def test_completed_game(client: TestClient, game_id: str) -> None:
    move(client, game_id, 1, "rock")
    move(client, game_id, 2, "paper")
    response = move(client, game_id, 1, "rock")
    assert response.status_code == 422
    assert response.json()["detail"] == "Game is already complete"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"player": 1},
        {"choice": "rock"},
        {"player": "x", "choice": "rock"},
        {"player": 1, "choice": 5},
    ],
)
def test_request_validation_errors(
    client: TestClient, game_id: str, payload: dict[str, object]
) -> None:
    response = client.post(f"/games/{game_id}/moves", json=payload)
    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)


def test_unexpected_error_returns_500(
    client: TestClient, game_id: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app import service

    def boom(*args: object, **kwargs: object) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(service, "_save_games", boom)
    response = move(client, game_id, 1, "rock")
    assert response.status_code == 500
    assert response.json()["detail"] == "An unexpected error occurred"


def test_persistence_multiple_games(client: TestClient, storage_path: Path) -> None:
    a = client.post("/games").json()["id"]
    b = client.post("/games").json()["id"]
    move(client, a, 1, "rock")
    stored = read_storage(storage_path)
    assert set(stored) == {a, b}
    assert stored[a]["player1_move"] == "rock"
    assert stored[b]["player1_move"] is None
