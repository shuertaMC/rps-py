from __future__ import annotations

from pathlib import Path

import pytest

from app import service


@pytest.fixture(autouse=True)
def storage(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "data" / "games.json"
    monkeypatch.setattr(service, "_STORAGE_PATH", path)
    return path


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
def test_winner_matrix(p1: str, p2: str, expected: str) -> None:
    game = service.create_game()
    service.make_move(game.id, 1, p1)
    result = service.make_move(game.id, 2, p2)
    assert result.winner == expected
    assert result.status == "complete"


def test_create_game(storage: Path) -> None:
    game = service.create_game()
    assert game.status == "waiting"
    assert game.player1_move is None and game.player2_move is None
    assert game.winner is None
    assert len(game.id) == 16
    assert storage.exists()
    assert game.id in service._load_games()


def test_make_move_player1_then_player2() -> None:
    game = service.create_game()
    first = service.make_move(game.id, 1, "rock")
    assert first.player1_move == "rock"
    assert first.status == "waiting" and first.winner is None
    second = service.make_move(game.id, 2, "scissors")
    assert second.status == "complete"
    assert second.winner == "player1"


def test_make_move_player2_then_player1() -> None:
    game = service.create_game()
    first = service.make_move(game.id, 2, "paper")
    assert first.player2_move == "paper"
    assert first.status == "waiting"
    second = service.make_move(game.id, 1, "rock")
    assert second.winner == "player2"
    assert second.status == "complete"


def test_state_persisted_round_trip() -> None:
    game = service.create_game()
    service.make_move(game.id, 1, "rock")
    stored = service._hydrate(service._load_games()[game.id])
    assert stored.player1_move == "rock"


@pytest.mark.parametrize("player", [0, 3, -1])
def test_invalid_player(player: int) -> None:
    game = service.create_game()
    with pytest.raises(ValueError, match="^Player must be 1 or 2$"):
        service.make_move(game.id, player, "rock")


def test_invalid_choice_message() -> None:
    game = service.create_game()
    with pytest.raises(ValueError) as exc:
        service.make_move(game.id, 1, "lizard")
    assert str(exc.value) == "Choice must be one of: paper, rock, scissors"


def test_unknown_game() -> None:
    with pytest.raises(KeyError):
        service.make_move("missing", 1, "rock")


def test_duplicate_move() -> None:
    game = service.create_game()
    service.make_move(game.id, 1, "rock")
    with pytest.raises(ValueError, match="^Player 1 has already made a move$"):
        service.make_move(game.id, 1, "paper")
    service.make_move(game.id, 2, "paper")


def test_duplicate_move_player2() -> None:
    game = service.create_game()
    service.make_move(game.id, 2, "rock")
    with pytest.raises(ValueError, match="^Player 2 has already made a move$"):
        service.make_move(game.id, 2, "paper")


def test_completed_game() -> None:
    game = service.create_game()
    service.make_move(game.id, 1, "rock")
    service.make_move(game.id, 2, "paper")
    with pytest.raises(ValueError, match="^Game is already complete$"):
        service.make_move(game.id, 1, "rock")
