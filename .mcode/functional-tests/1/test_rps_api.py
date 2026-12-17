import json, os, uuid
from pathlib import Path
import pytest
import requests

BASE = f"http://{os.environ.get('HOST','127.0.0.1')}:{os.environ.get('PORT','8000')}"
STORE = Path(os.environ["WORKSPACE_DIR"]) / "rps-py" / "var" / "data" / "games.json"


def new_game():
    r = requests.post(f"{BASE}/games", timeout=10)
    assert r.status_code == 201
    return r.json()


def move(gid, player, choice):
    return requests.post(f"{BASE}/games/{gid}/moves", json={"player": player, "choice": choice}, timeout=10)


class TestCreate:
    def test_create_game(self):
        g = new_game()
        assert g["status"] == "waiting" and g["winner"] is None
        assert g["player1_move"] is None and g["player2_move"] is None
        assert set(g) == {"id", "player1_move", "player2_move", "status", "winner", "created_at"}


class TestOutcomes:
    @pytest.mark.parametrize("c1,c2,exp", [
        ("rock", "scissors", "player1"), ("paper", "rock", "player1"), ("scissors", "paper", "player1"),
        ("scissors", "rock", "player2"), ("rock", "paper", "player2"), ("paper", "scissors", "player2"),
        ("rock", "rock", "draw"), ("paper", "paper", "draw"), ("scissors", "scissors", "draw"),
    ])
    def test_outcome(self, c1, c2, exp):
        gid = new_game()["id"]
        r = move(gid, 1, c1)
        assert r.status_code == 200 and r.json()["status"] == "waiting" and r.json()["player1_move"] == c1
        r = move(gid, 2, c2)
        assert r.status_code == 200
        b = r.json()
        assert b["winner"] == exp and b["status"] == "complete"
        assert b["player1_move"] == c1 and b["player2_move"] == c2

    def test_player2_first(self):
        gid = new_game()["id"]
        r = move(gid, 2, "rock")
        assert r.status_code == 200 and r.json()["player2_move"] == "rock" and r.json()["player1_move"] is None
        assert move(gid, 1, "scissors").json()["winner"] == "player2"


class TestErrors:
    def test_not_found(self):
        r = move("nonexistent" + uuid.uuid4().hex[:4], 1, "rock")
        assert r.status_code == 404 and r.json() == {"detail": "Game not found"}

    def test_invalid_choice(self):
        r = move(new_game()["id"], 1, "lizard")
        assert r.status_code == 422

    def test_invalid_player(self):
        assert move(new_game()["id"], 3, "rock").status_code == 422

    def test_missing_field(self):
        r = requests.post(f"{BASE}/games/{new_game()['id']}/moves", json={"player": 1}, timeout=10)
        assert r.status_code == 422

    def test_wrong_type(self):
        r = requests.post(f"{BASE}/games/{new_game()['id']}/moves", json={"player": "x", "choice": "rock"}, timeout=10)
        assert r.status_code == 422

    def test_duplicate_move(self):
        gid = new_game()["id"]
        assert move(gid, 1, "rock").status_code == 200
        r = move(gid, 1, "paper")
        assert r.status_code == 422 and "already made" in r.json()["detail"]

    def test_complete_game(self):
        gid = new_game()["id"]
        move(gid, 1, "rock"); move(gid, 2, "paper")
        r = move(gid, 1, "rock")
        assert r.status_code == 422 and "complete" in r.json()["detail"]


class TestPersistence:
    def test_saved_to_file(self):
        gid = new_game()["id"]
        move(gid, 1, "rock"); move(gid, 2, "rock")
        data = json.loads(STORE.read_text())
        assert data[gid]["winner"] == "draw" and data[gid]["status"] == "complete"
        assert data[gid]["player1_move"] == "rock"

    def test_state_across_requests(self):
        gid = new_game()["id"]
        move(gid, 1, "paper")
        assert json.loads(STORE.read_text())[gid]["player1_move"] == "paper"
        assert move(gid, 2, "scissors").json()["winner"] == "player2"

    def test_load_existing_file_record(self):
        gid = "ftrun_" + uuid.uuid4().hex[:8]
        original = STORE.read_text()
        data = json.loads(original)
        data[gid] = {"id": gid, "player1_move": "paper", "player2_move": None, "status": "waiting",
                     "winner": None, "created_at": "2026-01-01T00:00:00+00:00"}
        STORE.write_text(json.dumps(data, indent=4))
        try:
            r = move(gid, 2, "rock")
            assert r.status_code == 200
            b = r.json()
            assert b["winner"] == "player1" and b["status"] == "complete" and b["created_at"] == "2026-01-01T00:00:00+00:00"
            assert move(gid, 1, "rock").status_code == 422
        finally:
            d = json.loads(STORE.read_text())
            d.pop(gid, None)
            STORE.write_text(json.dumps(d, indent=4))
