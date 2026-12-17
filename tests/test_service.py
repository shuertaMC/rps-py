from __future__ import annotations

import pytest

from rps.enums import Choice, Status, Winner
from rps.errors import (
    GameComplete,
    GameNotFound,
    InvalidChoice,
    InvalidPlayer,
    MoveAlreadyMade,
)
from rps.service import GameService
from tests.conftest import FakeRepository


def test_create_game(service: GameService, repo: FakeRepository) -> None:
    game = service.create_game()
    assert len(game.id) == 16
    assert game.status == Status.WAITING
    assert game.winner is None
    assert game.player1_move is None
    assert repo.games[game.id] == game


def test_first_move_waits(service: GameService) -> None:
    game = service.create_game()
    result = service.make_move(game.id, 1, "rock")
    assert result.player1_move == Choice.ROCK
    assert result.status == Status.WAITING


def test_second_move_completes(service: GameService, repo: FakeRepository) -> None:
    game = service.create_game()
    service.make_move(game.id, 2, "scissors")
    result = service.make_move(game.id, 1, "rock")
    assert result.status == Status.COMPLETE
    assert result.winner == Winner.PLAYER1
    assert repo.games[game.id].winner == Winner.PLAYER1


@pytest.mark.parametrize("player", [0, 3, -1])
def test_invalid_player(service: GameService, player: int) -> None:
    game = service.create_game()
    with pytest.raises(InvalidPlayer, match="Player must be 1 or 2"):
        service.make_move(game.id, player, "rock")


def test_invalid_choice(service: GameService) -> None:
    game = service.create_game()
    with pytest.raises(
        InvalidChoice, match="Choice must be one of: paper, rock, scissors"
    ):
        service.make_move(game.id, 1, "lizard")


def test_unknown_game(service: GameService) -> None:
    with pytest.raises(GameNotFound):
        service.make_move("missing", 1, "rock")


def test_validation_precedes_lookup(service: GameService) -> None:
    with pytest.raises(InvalidPlayer):
        service.make_move("missing", 5, "rock")


@pytest.mark.parametrize("player", [1, 2])
def test_duplicate_move(service: GameService, player: int) -> None:
    game = service.create_game()
    service.make_move(game.id, player, "rock")
    with pytest.raises(
        MoveAlreadyMade, match=f"Player {player} has already made a move"
    ):
        service.make_move(game.id, player, "paper")


def test_complete_game(service: GameService) -> None:
    game = service.create_game()
    service.make_move(game.id, 1, "rock")
    service.make_move(game.id, 2, "rock")
    with pytest.raises(GameComplete, match="Game is already complete"):
        service.make_move(game.id, 1, "paper")
