import itertools
import pytest
import requests

BASE = "http://127.0.0.1:8000"
T = 10


def new_game():
    r = requests.post(f"{BASE}/games", timeout=T)
    assert r.status_code == 201
    return r.json()


def move(gid, player, choice):
    return requests.post(f"{BASE}/games/{gid}/moves", json={"player": player, "choice": choice}, timeout=T)


def test_create_game():
    g = new_game()
    assert g["status"] == "waiting" and g["winner"] is None
    assert g["player1_move"] is None and g["player2_move"] is None and g["id"]


@pytest.mark.parametrize("p1,p2", list(itertools.product(["rock", "paper", "scissors"], repeat=2)))
def test_full_game_winner(p1, p2):
    beats = {"rock": "scissors", "scissors": "paper", "paper": "rock"}
    exp = "draw" if p1 == p2 else ("player1" if beats[p1] == p2 else "player2")
    gid = new_game()["id"]
    r = move(gid, 1, p1)
    assert r.status_code == 200 and r.json()["status"] == "waiting"
    r = move(gid, 2, p2)
    assert r.status_code == 200
    b = r.json()
    assert b["status"] == "complete" and b["winner"] == exp
    assert b["player1_move"] == p1 and b["player2_move"] == p2


def test_player2_first_order():
    gid = new_game()["id"]
    r = move(gid, 2, "rock")
    assert r.status_code == 200 and r.json()["player2_move"] == "rock" and r.json()["status"] == "waiting"
    r = move(gid, 1, "scissors")
    assert r.json()["winner"] == "player2"


def test_unknown_game_404():
    assert move("doesnotexist", 1, "rock").status_code == 404


def test_invalid_player_422():
    assert move(new_game()["id"], 3, "rock").status_code == 422


def test_invalid_choice_422():
    assert move(new_game()["id"], 1, "lizard").status_code == 422


@pytest.mark.parametrize("player", [1, 2])
def test_repeated_move_422(player):
    gid = new_game()["id"]
    assert move(gid, player, "rock").status_code == 200
    assert move(gid, player, "paper").status_code == 422


def test_completed_game_422():
    gid = new_game()["id"]
    move(gid, 1, "rock"); move(gid, 2, "paper")
    assert move(gid, 1, "rock").status_code == 422


def test_missing_body_field_422():
    r = requests.post(f"{BASE}/games/x/moves", json={"player": 1}, timeout=T)
    assert r.status_code == 422
