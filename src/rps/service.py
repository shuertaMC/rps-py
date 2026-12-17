"""Game use-cases: creation and moves, with validation."""

from __future__ import annotations

import secrets
from datetime import UTC, datetime

from rps.enums import Choice, Status
from rps.errors import (
    GameComplete,
    GameNotFound,
    InvalidChoice,
    InvalidPlayer,
    MoveAlreadyMade,
)
from rps.models import Game
from rps.repository import GameRepository
from rps.rules import determine_winner


class GameService:
    def __init__(self, repository: GameRepository) -> None:
        self._repository = repository

    def create_game(self) -> Game:
        game = Game(
            id=secrets.token_hex(8),
            created_at=datetime.now(UTC).isoformat(),
        )
        self._repository.save(game)
        return game

    def make_move(self, game_id: str, player: int, choice: str) -> Game:
        if player not in (1, 2):
            raise InvalidPlayer
        try:
            parsed = Choice(choice)
        except ValueError:
            raise InvalidChoice from None

        game = self._repository.get(game_id)
        if game is None:
            raise GameNotFound(game_id)
        if game.status == Status.COMPLETE:
            raise GameComplete

        if player == 1:
            if game.player1_move is not None:
                raise MoveAlreadyMade(player)
            game.player1_move = parsed
        else:
            if game.player2_move is not None:
                raise MoveAlreadyMade(player)
            game.player2_move = parsed

        if game.player1_move is not None and game.player2_move is not None:
            game.winner = determine_winner(game.player1_move, game.player2_move)
            game.status = Status.COMPLETE

        self._repository.save(game)
        return game
