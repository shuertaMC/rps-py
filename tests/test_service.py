from __future__ import annotations

import json
from pathlib import Path

import pytest

from app import service
from app.service import Move

MOVES: list[Move] = ["rock", "paper", "scissors"]


@pytest.mark.parametrize("p1", MOVES)
@pytest.mark.parametrize("p2", MOVES)
def test_determine_winner_matrix(p1: Move, p2: Move) -> None:
    expected = {
        ("rock", "rock"): "draw",
        ("paper", "paper"): "draw",
        ("scissors", "scissors"): "draw",
        ("rock", "scissors"): "player1",
        ("scissors", "paper"): "player1",
        ("paper", "rock"): "player1",
        ("scissors", "rock"): "player2",
        ("paper", "scissors"): "player2",
        ("rock", "paper"): "player2",
    }
    assert service._determine_winner(p1, p2) == expected[(p1, p2)]


def test_create_game_waiting() -> None:
    game = service.create_game()
    assert game.status == "waiting"
    assert game.player1_move is None and game.player2_move is None
    assert game.winner is None
    assert len(game.id) == 16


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


@pytest.mark.parametrize("player", [1, 2])
def test_repeated_move(player: int) -> None:
    game = service.create_game()
    service.make_move(game.id, player, "rock")
    with pytest.raises(ValueError, match=f"Player {player} has already made a move"):
        service.make_move(game.id, player, "paper")


def test_completed_game() -> None:
    game = service.create_game()
    service.make_move(game.id, 1, "rock")
    service.make_move(game.id, 2, "paper")
    with pytest.raises(ValueError, match="Game is already complete"):
        service.make_move(game.id, 1, "rock")


def test_waiting_to_complete_transition() -> None:
    game = service.create_game()
    after_first = service.make_move(game.id, 2, "paper")
    assert after_first.status == "waiting"
    assert after_first.winner is None
    assert after_first.player2_move == "paper"
    final = service.make_move(game.id, 1, "rock")
    assert final.status == "complete"
    assert final.winner == "player2"


def test_json_round_trip(storage_path: Path) -> None:
    game = service.create_game()
    service.make_move(game.id, 1, "rock")
    raw = json.loads(storage_path.read_text())
    assert raw[game.id]["player1_move"] == "rock"
    assert service._hydrate(raw[game.id]) == service._hydrate(service._load_games()[game.id])
    assert storage_path.read_text().startswith("{\n    ")


def test_load_missing_file_returns_empty(storage_path: Path) -> None:
    assert not storage_path.exists()
    assert service._load_games() == {}


def test_real_storage_untouched(storage_path: Path) -> None:
    real = Path(service.__file__).parent.parent / "var" / "data" / "games.json"
    before = real.read_bytes() if real.exists() else None
    service.create_game()
    after = real.read_bytes() if real.exists() else None
    assert before == after
    assert storage_path != real
