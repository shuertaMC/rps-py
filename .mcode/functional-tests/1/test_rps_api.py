import json
import os
from pathlib import Path

import pytest
import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"
STORE = Path(__file__).resolve().parents[3] / "var" / "data" / "games.json"
T = 10


def new_game():
    r = requests.post(f"{BASE}/games", timeout=T)
    assert r.status_code == 201
    return r.json()


def move(gid, player, choice):
    return requests.post(f"{BASE}/games/{gid}/moves", json={"player": player, "choice": choice}, timeout=T)


def stored():
    return json.loads(STORE.read_text())


class TestCreateGame:
    def test_create_game(self):
        r = requests.post(f"{BASE}/games", timeout=T)
        assert r.status_code == 201
        g = r.json()
        assert g["status"] == "waiting"
        assert g["player1_move"] is None and g["player2_move"] is None
        assert g["winner"] is None and g["id"] and g["created_at"]

    def test_create_game_persisted(self):
        g = new_game()
        assert g["id"] in stored()
        assert stored()[g["id"]]["status"] == "waiting"


class TestMoves:
    def test_both_moves_player1_wins(self):
        g = new_game()
        r1 = move(g["id"], 1, "rock")
        assert r1.status_code == 200
        assert r1.json()["status"] == "waiting" and r1.json()["player1_move"] == "rock"
        r2 = move(g["id"], 2, "scissors")
        assert r2.status_code == 200
        b = r2.json()
        assert b["status"] == "complete" and b["winner"] == "player1"
        rec = stored()[g["id"]]
        assert rec["winner"] == "player1" and rec["player2_move"] == "scissors"

    @pytest.mark.parametrize("c1,c2,w", [
        ("rock", "paper", "player2"), ("paper", "rock", "player1"),
        ("scissors", "paper", "player1"), ("scissors", "rock", "player2"),
        ("paper", "scissors", "player2"), ("rock", "rock", "draw"),
        ("paper", "paper", "draw"), ("scissors", "scissors", "draw"),
    ])
    def test_winner_matrix(self, c1, c2, w):
        g = new_game()
        assert move(g["id"], 2, c2).status_code == 200  # order independent
        r = move(g["id"], 1, c1)
        assert r.status_code == 200
        assert r.json()["winner"] == w

    def test_unknown_game_404(self):
        r = move("doesnotexist", 1, "rock")
        assert r.status_code == 404

    def test_invalid_player_422(self):
        g = new_game()
        assert move(g["id"], 3, "rock").status_code == 422

    def test_invalid_choice_422(self):
        g = new_game()
        assert move(g["id"], 1, "lizard").status_code == 422

    def test_duplicate_move_422(self):
        g = new_game()
        assert move(g["id"], 1, "rock").status_code == 200
        assert move(g["id"], 1, "paper").status_code == 422
        assert stored()[g["id"]]["player1_move"] == "rock"

    def test_move_on_complete_game_422(self):
        g = new_game()
        move(g["id"], 1, "rock"); move(g["id"], 2, "paper")
        assert move(g["id"], 1, "rock").status_code == 422

    def test_missing_field_422(self):
        g = new_game()
        r = requests.post(f"{BASE}/games/{g['id']}/moves", json={"player": 1}, timeout=T)
        assert r.status_code == 422
