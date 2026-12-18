import json
from pathlib import Path

import pytest

from app import service
from app.service import Move


@pytest.mark.parametrize(
    ("p1", "p2", "expected"),
    [
        ("rock", "rock", "draw"),
        ("paper", "paper", "draw"),
        ("scissors", "scissors", "draw"),
        ("rock", "scissors", "player1"),
        ("scissors", "paper", "player1"),
        ("paper", "rock", "player1"),
        ("scissors", "rock", "player2"),
        ("paper", "scissors", "player2"),
        ("rock", "paper", "player2"),
    ],
)
def test_determine_winner(p1: Move, p2: Move, expected: str) -> None:
    assert service._determine_winner(p1, p2) == expected


def test_create_game_persists(isolated_storage: Path) -> None:
    game = service.create_game()
    assert game.status == "waiting"
    assert game.player1_move is None
    assert game.winner is None
    stored = json.loads(isolated_storage.read_text())
    assert stored[game.id]["status"] == "waiting"


def test_make_move_to_completion() -> None:
    game = service.create_game()
    first = service.make_move(game.id, 1, "rock")
    assert first.status == "waiting"
    assert first.player1_move == "rock"
    done = service.make_move(game.id, 2, "scissors")
    assert done.status == "complete"
    assert done.winner == "player1"


def test_make_move_player2_first() -> None:
    game = service.create_game()
    service.make_move(game.id, 2, "rock")
    done = service.make_move(game.id, 1, "rock")
    assert done.winner == "draw"


@pytest.mark.parametrize("player", [0, 3, -1])
def test_invalid_player(player: int) -> None:
    with pytest.raises(ValueError, match="Player must be 1 or 2"):
        service.make_move("x", player, "rock")


def test_invalid_choice() -> None:
    with pytest.raises(ValueError, match="Choice must be one of: paper, rock, scissors"):
        service.make_move("x", 1, "lizard")


def test_unknown_game() -> None:
    with pytest.raises(KeyError):
        service.make_move("nope", 1, "rock")


def test_completed_game() -> None:
    game = service.create_game()
    service.make_move(game.id, 1, "rock")
    service.make_move(game.id, 2, "paper")
    with pytest.raises(ValueError, match="already complete"):
        service.make_move(game.id, 1, "rock")


def test_repeated_move() -> None:
    game = service.create_game()
    service.make_move(game.id, 1, "rock")
    with pytest.raises(ValueError, match="Player 1 has already made a move"):
        service.make_move(game.id, 1, "paper")
