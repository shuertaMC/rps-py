import json
import os
from pathlib import Path

import pytest
import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"
DATA = Path(os.environ.get("RPS_DATA_PATH", Path(__file__).resolve().parents[3] / "var/data/games.json"))


@pytest.fixture(autouse=True)
def _up():
    assert requests.get(f"{BASE}/health", timeout=5).status_code == 200


def new_game():
    r = requests.post(f"{BASE}/games", timeout=10)
    assert r.status_code == 201
    return r.json()["id"]


def move(gid, player, choice):
    return requests.post(f"{BASE}/games/{gid}/moves", json={"player": player, "choice": choice}, timeout=10)


def test_health():
    r = requests.get(f"{BASE}/health", timeout=5)
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_create_game():
    r = requests.post(f"{BASE}/games", timeout=10)
    assert r.status_code == 201
    b = r.json()
    assert b["status"] == "waiting" and b["player1_move"] is None and b["player2_move"] is None
    assert b["winner"] is None and b["id"] and b["created_at"]


def test_player1_wins():
    g = new_game()
    r1 = move(g, 1, "rock")
    assert r1.status_code == 200 and r1.json()["status"] == "waiting"
    r2 = move(g, 2, "scissors")
    assert r2.status_code == 200
    b = r2.json()
    assert b["status"] == "complete" and b["winner"] == "player1"


def test_player2_wins():
    g = new_game()
    move(g, 1, "rock")
    b = move(g, 2, "paper").json()
    assert b["status"] == "complete" and b["winner"] == "player2"


def test_draw():
    g = new_game()
    move(g, 2, "paper")
    b = move(g, 1, "paper").json()
    assert b["status"] == "complete" and b["winner"] == "draw"


def test_persisted_json_format():
    g = new_game()
    move(g, 1, "scissors")
    move(g, 2, "paper")
    text = DATA.read_text()
    data = json.loads(text)
    assert text.startswith("{\n    \"")  # 4-space indent
    assert text == json.dumps(data, indent=4)
    rec = data[g]
    assert rec["player1_move"] == "scissors" and rec["player2_move"] == "paper"
    assert rec["status"] == "complete" and rec["winner"] == "player1"
    assert set(rec) == {"id", "player1_move", "player2_move", "status", "winner", "created_at"}


def test_game_not_found():
    r = move("doesnotexist", 1, "rock")
    assert r.status_code == 404 and r.json() == {"detail": "Game not found"}


@pytest.mark.parametrize("player", [0, 3, -1])
def test_invalid_player(player):
    r = move(new_game(), player, "rock")
    assert r.status_code == 422 and r.json()["detail"] == "Player must be 1 or 2"


def test_invalid_choice():
    r = move(new_game(), 1, "lizard")
    assert r.status_code == 422
    assert r.json()["detail"] == "Choice must be one of: paper, rock, scissors"


def test_duplicate_move():
    g = new_game()
    assert move(g, 1, "rock").status_code == 200
    r = move(g, 1, "paper")
    assert r.status_code == 422 and r.json()["detail"] == "Player 1 has already made a move"


def test_move_on_completed_game():
    g = new_game()
    move(g, 1, "rock")
    move(g, 2, "rock")
    r = move(g, 1, "rock")
    assert r.status_code == 422 and r.json()["detail"] == "Game is already complete"


def test_missing_body_field():
    g = new_game()
    r = requests.post(f"{BASE}/games/{g}/moves", json={"player": 1}, timeout=10)
    assert r.status_code == 422


def test_wrong_type_player():
    g = new_game()
    r = requests.post(f"{BASE}/games/{g}/moves", json={"player": "abc", "choice": "rock"}, timeout=10)
    assert r.status_code == 422
