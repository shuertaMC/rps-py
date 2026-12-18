import os, requests

BASE = "http://localhost:%s" % os.environ.get("RPS_PORT", "8000")
REPO = os.path.join(os.path.dirname(__file__), "..", "..", "..")


def test_rps_game_flow_unchanged():
    r = requests.post(BASE + "/games", timeout=10)
    assert r.status_code == 201
    g = r.json()
    assert g["status"] == "waiting" and g["winner"] is None
    r = requests.post(f"{BASE}/games/{g['id']}/moves", json={"player": 1, "choice": "rock"}, timeout=10)
    assert r.status_code == 200 and r.json()["player1_move"] == "rock"
    r = requests.post(f"{BASE}/games/{g['id']}/moves", json={"player": 2, "choice": "scissors"}, timeout=10)
    assert r.status_code == 200
    assert r.json()["status"] == "complete" and r.json()["winner"] == "player1"


def test_rps_invalid_move_422():
    g = requests.post(BASE + "/games", timeout=10).json()
    r = requests.post(f"{BASE}/games/{g['id']}/moves", json={"player": 1, "choice": "lizard"}, timeout=10)
    assert r.status_code == 422


def test_gitattributes_content():
    with open(os.path.join(REPO, ".gitattributes")) as f:
        assert f.read().strip() == "* text=auto eol=lf"
