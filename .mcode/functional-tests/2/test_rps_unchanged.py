import os
import requests

BASE = f"http://localhost:{os.environ.get('PORT', '8000')}"
T = 10


def test_create_and_play_unchanged():
    r = requests.post(f"{BASE}/games", timeout=T)
    assert r.status_code == 201
    gid = r.json()["id"]
    a = requests.post(f"{BASE}/games/{gid}/moves", json={"player": 1, "choice": "rock"}, timeout=T)
    assert a.status_code == 200
    b = requests.post(f"{BASE}/games/{gid}/moves", json={"player": 2, "choice": "scissors"}, timeout=T)
    assert b.status_code == 200
    assert b.json()["winner"] == "player1"


def test_unknown_game_404_unchanged():
    r = requests.post(f"{BASE}/games/does-not-exist/moves", json={"player": 1, "choice": "rock"}, timeout=T)
    assert r.status_code == 404
