"""Black-box characterization tests pinning the public HTTP behaviour."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    import app.service as service

    path = tmp_path / "data" / "games.json"
    monkeypatch.setattr(service, "_STORAGE_PATH", path)
    return path


@pytest.fixture
def client(storage: Path) -> Iterator[TestClient]:
    from main import app

    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


def _create(client: TestClient) -> str:
    resp = client.post("/games")
    assert resp.status_code == 201
    game_id: str = resp.json()["id"]
    return game_id


def _move(client: TestClient, game_id: str, player: int, choice: str) -> object:
    return client.post(
        f"/games/{game_id}/moves", json={"player": player, "choice": choice}
    )


def test_create_game_shape(client: TestClient) -> None:
    resp = client.post("/games")
    assert resp.status_code == 201
    body = resp.json()
    assert set(body) == {
        "id",
        "player1_move",
        "player2_move",
        "status",
        "winner",
        "created_at",
    }
    assert len(body["id"]) == 16
    assert body["player1_move"] is None
    assert body["player2_move"] is None
    assert body["status"] == "waiting"
    assert body["winner"] is None
    assert isinstance(body["created_at"], str)


def test_unknown_game_404(client: TestClient) -> None:
    resp = client.post("/games/nope/moves", json={"player": 1, "choice": "rock"})
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Game not found"}


def test_invalid_player_422(client: TestClient) -> None:
    gid = _create(client)
    resp = client.post(f"/games/{gid}/moves", json={"player": 3, "choice": "rock"})
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Player must be 1 or 2"}


def test_invalid_choice_422(client: TestClient) -> None:
    gid = _create(client)
    resp = client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "lizard"})
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Choice must be one of: paper, rock, scissors"}


def test_validation_happens_before_lookup(client: TestClient) -> None:
    resp = client.post("/games/nope/moves", json={"player": 9, "choice": "rock"})
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Player must be 1 or 2"}


def test_duplicate_move_422(client: TestClient) -> None:
    gid = _create(client)
    assert client.post(
        f"/games/{gid}/moves", json={"player": 1, "choice": "rock"}
    ).status_code == 200
    resp = client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "paper"})
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Player 1 has already made a move"}


def test_first_move_keeps_waiting(client: TestClient) -> None:
    gid = _create(client)
    resp = client.post(f"/games/{gid}/moves", json={"player": 2, "choice": "paper"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["player1_move"] is None
    assert body["player2_move"] == "paper"
    assert body["status"] == "waiting"
    assert body["winner"] is None


def test_completed_game_422(client: TestClient) -> None:
    gid = _create(client)
    client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "rock"})
    client.post(f"/games/{gid}/moves", json={"player": 2, "choice": "paper"})
    resp = client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "rock"})
    assert resp.status_code == 422
    assert resp.json() == {"detail": "Game is already complete"}


@pytest.mark.parametrize(
    ("p1", "p2", "winner"),
    [
        ("rock", "rock", "draw"),
        ("rock", "paper", "player2"),
        ("rock", "scissors", "player1"),
        ("paper", "rock", "player1"),
        ("paper", "paper", "draw"),
        ("paper", "scissors", "player2"),
        ("scissors", "rock", "player2"),
        ("scissors", "paper", "player1"),
        ("scissors", "scissors", "draw"),
    ],
)
def test_outcomes(client: TestClient, p1: str, p2: str, winner: str) -> None:
    gid = _create(client)
    client.post(f"/games/{gid}/moves", json={"player": 1, "choice": p1})
    resp = client.post(f"/games/{gid}/moves", json={"player": 2, "choice": p2})
    assert resp.status_code == 200
    body = resp.json()
    assert body["player1_move"] == p1
    assert body["player2_move"] == p2
    assert body["status"] == "complete"
    assert body["winner"] == winner


def test_games_json_format(client: TestClient, storage: Path) -> None:
    gid = _create(client)
    created = client.post("/games").json()
    client.post(f"/games/{gid}/moves", json={"player": 1, "choice": "rock"})
    client.post(f"/games/{gid}/moves", json={"player": 2, "choice": "scissors"})
    final = client.post("/games").json()

    raw = storage.read_text()
    data = json.loads(raw)
    assert raw == json.dumps(data, indent=4)
    assert list(data)[0] == gid
    assert set(data) == {gid, created["id"], final["id"]}
    assert data[gid]["status"] == "complete"
    assert list(data[gid]) == [
        "id",
        "player1_move",
        "player2_move",
        "status",
        "winner",
        "created_at",
    ]
    assert data[gid]["winner"] == "player1"
    assert raw.startswith('{\n    "' + gid + '": {\n        "id": "' + gid + '",')
