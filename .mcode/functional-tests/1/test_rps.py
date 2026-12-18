import json, os, pytest, requests

BASE = "http://localhost:%s" % os.environ.get("RPS_PORT", "8000")
STORE = os.path.join(os.path.dirname(__file__), "..", "..", "..", "var", "data", "games.json")


def new_game():
    r = requests.post(BASE + "/games", timeout=10)
    assert r.status_code == 201
    return r.json()


def move(gid, player, choice):
    return requests.post(f"{BASE}/games/{gid}/moves", json={"player": player, "choice": choice}, timeout=10)


def test_create_game():
    g = new_game()
    assert g["status"] == "waiting" and g["winner"] is None
    assert g["player1_move"] is None and g["player2_move"] is None
    assert g["id"] and g["created_at"]


@pytest.mark.parametrize("c1,c2,w", [
    ("rock", "scissors", "player1"), ("scissors", "rock", "player2"),
    ("paper", "rock", "player1"), ("rock", "paper", "player2"),
    ("scissors", "paper", "player1"), ("paper", "scissors", "player2"),
    ("rock", "rock", "draw"), ("paper", "paper", "draw"), ("scissors", "scissors", "draw"),
])
def test_winner_resolution(c1, c2, w):
    gid = new_game()["id"]
    r = move(gid, 1, c1)
    assert r.status_code == 200
    assert r.json()["status"] == "waiting" and r.json()["player1_move"] == c1
    r = move(gid, 2, c2)
    assert r.status_code == 200
    j = r.json()
    assert j["status"] == "complete" and j["winner"] == w


def test_unknown_game_404():
    assert move("doesnotexist", 1, "rock").status_code == 404


@pytest.mark.parametrize("player,choice", [(3, "rock"), (0, "rock"), (1, "lizard"), (1, "")])
def test_invalid_input_422(player, choice):
    gid = new_game()["id"]
    assert move(gid, player, choice).status_code == 422


def test_malformed_body_422():
    gid = new_game()["id"]
    r = requests.post(f"{BASE}/games/{gid}/moves", json={"player": "x"}, timeout=10)
    assert r.status_code == 422


def test_repeated_move_422():
    gid = new_game()["id"]
    assert move(gid, 1, "rock").status_code == 200
    assert move(gid, 1, "paper").status_code == 422


def test_complete_game_422():
    gid = new_game()["id"]
    move(gid, 1, "rock"); move(gid, 2, "paper")
    assert move(gid, 1, "rock").status_code == 422


def test_persistence():
    gid = new_game()["id"]
    move(gid, 1, "rock"); move(gid, 2, "scissors")
    with open(STORE) as f:
        data = json.load(f)
    assert data[gid]["status"] == "complete" and data[gid]["winner"] == "player1"
