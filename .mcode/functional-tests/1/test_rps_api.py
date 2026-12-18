import json
import os
from pathlib import Path

import pytest
import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"
STORE = Path(__file__).resolve().parents[3] / "var" / "data" / "games.json"


@pytest.fixture(autouse=True, scope="module")
def _up():
    r = requests.post(f"{BASE}/games", timeout=10)
    assert r.status_code == 201


def new_game():
    return requests.post(f"{BASE}/games", timeout=10).json()["id"]


def move(gid, player, choice):
    return requests.post(f"{BASE}/games/{gid}/moves", json={"player": player, "choice": choice}, timeout=10)


def test_create_game():
    r = requests.post(f"{BASE}/games", timeout=10)
    assert r.status_code == 201
    g = r.json()
    assert set(g) == {"id", "player1_move", "player2_move", "status", "winner", "created_at"}
    assert g["status"] == "waiting" and g["winner"] is None
    assert g["player1_move"] is None and g["player2_move"] is None


def test_first_move_keeps_waiting():
    gid = new_game()
    r = move(gid, 1, "rock")
    assert r.status_code == 200
    assert r.json()["player1_move"] == "rock" and r.json()["status"] == "waiting"


@pytest.mark.parametrize(
    "c1,c2,winner",
    [("rock", "scissors", "player1"), ("rock", "paper", "player2"), ("paper", "paper", "draw")],
)
def test_completion_winner(c1, c2, winner):
    gid = new_game()
    assert move(gid, 1, c1).status_code == 200
    r = move(gid, 2, c2)
    assert r.status_code == 200
    assert r.json()["status"] == "complete" and r.json()["winner"] == winner


def test_unknown_game_404():
    assert move("doesnotexist", 1, "rock").status_code == 404


def test_invalid_player_422():
    assert move(new_game(), 3, "rock").status_code == 422


def test_invalid_choice_422():
    assert move(new_game(), 1, "lizard").status_code == 422


def test_duplicate_move_422():
    gid = new_game()
    assert move(gid, 1, "rock").status_code == 200
    assert move(gid, 1, "paper").status_code == 422


def test_completed_game_422():
    gid = new_game()
    move(gid, 1, "rock")
    move(gid, 2, "paper")
    assert move(gid, 1, "rock").status_code == 422


def test_missing_body_field_422():
    r = requests.post(f"{BASE}/games/{new_game()}/moves", json={"player": 1}, timeout=10)
    assert r.status_code == 422


def test_persistence_to_file():
    gid = new_game()
    move(gid, 1, "scissors")
    data = json.loads(STORE.read_text())
    assert data[gid]["player1_move"] == "scissors"
    assert data[gid]["status"] == "waiting"
