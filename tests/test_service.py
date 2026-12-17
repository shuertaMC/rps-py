import json
from pathlib import Path

import pytest

from app import service
from app.models import Choice, Winner

CASES: list[tuple[Choice, Choice, Winner]] = [
    ("rock", "rock", "draw"),
    ("paper", "paper", "draw"),
    ("scissors", "scissors", "draw"),
    ("rock", "scissors", "player1"),
    ("rock", "paper", "player2"),
    ("paper", "rock", "player1"),
    ("paper", "scissors", "player2"),
    ("scissors", "paper", "player1"),
    ("scissors", "rock", "player2"),
]


@pytest.mark.parametrize(("p1", "p2", "expected"), CASES)
def test_determine_winner(p1: Choice, p2: Choice, expected: Winner) -> None:
    assert service._determine_winner(p1, p2) == expected


def test_load_games_empty() -> None:
    assert service._load_games() == {}


def test_create_game_persists(_tmp_storage: Path) -> None:
    game = service.create_game()
    assert game.status == "waiting"
    assert game.id in json.loads(_tmp_storage.read_text())


def test_invalid_player() -> None:
    game = service.create_game()
    with pytest.raises(ValueError, match="Player must be 1 or 2"):
        service.make_move(game.id, 3, "rock")


def test_invalid_choice() -> None:
    game = service.create_game()
    with pytest.raises(ValueError, match="Choice must be one of: paper, rock, scissors"):
        service.make_move(game.id, 1, "lizard")


def test_unknown_game() -> None:
    with pytest.raises(KeyError):
        service.make_move("nope", 1, "rock")


def test_duplicate_move() -> None:
    game = service.create_game()
    service.make_move(game.id, 1, "rock")
    with pytest.raises(ValueError, match="Player 1 has already made a move"):
        service.make_move(game.id, 1, "paper")


def test_second_move_completes_game() -> None:
    game = service.create_game()
    service.make_move(game.id, 1, "rock")
    result = service.make_move(game.id, 2, "scissors")
    assert result.status == "complete"
    assert result.winner == "player1"
    reloaded = service._hydrate(service._load_games()[game.id])
    assert reloaded == result


def test_move_after_completion() -> None:
    game = service.create_game()
    service.make_move(game.id, 1, "rock")
    service.make_move(game.id, 2, "rock")
    with pytest.raises(ValueError, match="Game is already complete"):
        service.make_move(game.id, 1, "paper")
