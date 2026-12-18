import os
import pytest
import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"


def new_game():
    r = requests.post(f"{BASE}/games", timeout=10)
    assert r.status_code == 201
    return r.json()["id"]


def move(gid, player, choice):
    return requests.post(f"{BASE}/games/{gid}/moves", json={"player": player, "choice": choice}, timeout=10)


def test_create_game():
    r = requests.post(f"{BASE}/games", timeout=10)
    assert r.status_code == 201
    b = r.json()
    assert b["status"] == "waiting" and b["winner"] is None
    assert b["player1_move"] is None and b["player2_move"] is None and b["id"] and b["created_at"]


def test_full_flow_winner():
    gid = new_game()
    r1 = move(gid, 1, "rock")
    assert r1.status_code == 200
    assert r1.json()["status"] == "waiting" and r1.json()["player1_move"] == "rock"
    r2 = move(gid, 2, "scissors")
    assert r2.status_code == 200
    b = r2.json()
    assert b["status"] == "complete" and b["winner"] == "player1"
    assert b["player1_move"] == "rock" and b["player2_move"] == "scissors"


def test_draw_and_player2_win():
    gid = new_game()
    move(gid, 2, "paper")
    r = move(gid, 1, "rock")
    assert r.json()["winner"] == "player2"
    gid = new_game()
    move(gid, 1, "paper")
    assert move(gid, 2, "paper").json()["winner"] == "draw"


def test_game_not_found():
    r = move("doesnotexist", 1, "rock")
    assert r.status_code == 404
    assert r.json() == {"detail": "Game not found"}


@pytest.mark.parametrize("player", [0, 3])
def test_invalid_player(player):
    r = move(new_game(), player, "rock")
    assert r.status_code == 422
    assert r.json()["detail"] == "Player must be 1 or 2"


def test_invalid_choice():
    r = move(new_game(), 1, "lizard")
    assert r.status_code == 422
    assert "Choice must be one of" in r.json()["detail"]


def test_repeated_move():
    gid = new_game()
    assert move(gid, 1, "rock").status_code == 200
    r = move(gid, 1, "paper")
    assert r.status_code == 422
    assert r.json()["detail"] == "Player 1 has already made a move"


def test_completed_game():
    gid = new_game()
    move(gid, 1, "rock")
    move(gid, 2, "paper")
    r = move(gid, 1, "rock")
    assert r.status_code == 422
    assert r.json()["detail"] == "Game is already complete"


def test_missing_required_field():
    r = requests.post(f"{BASE}/games/x/moves", json={"player": 1}, timeout=10)
    assert r.status_code == 422
