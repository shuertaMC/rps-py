from __future__ import annotations

import json
import os
import secrets
from datetime import datetime, timezone
from pathlib import Path
from typing import TypedDict, cast

from .models import Choice, Game, Winner


class GameRecord(TypedDict):
    id: str
    player1_move: Choice | None
    player2_move: Choice | None
    status: str
    winner: Winner | None
    created_at: str

_STORAGE_PATH = Path(__file__).parent.parent / "var" / "data" / "games.json"

_VALID_CHOICES: set[str] = {"rock", "paper", "scissors"}

_BEATS: dict[Choice, set[Choice]] = {
    "rock": {"scissors"},
    "scissors": {"paper"},
    "paper": {"rock"},
}


def _load_games() -> dict[str, GameRecord]:
    if not _STORAGE_PATH.exists():
        return {}
    with open(_STORAGE_PATH) as f:
        return cast(dict[str, GameRecord], json.load(f))


def _save_games(games: dict[str, GameRecord]) -> None:
    _STORAGE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(_STORAGE_PATH, "w") as f:
        json.dump(games, f, indent=4)


def _hydrate(data: GameRecord) -> Game:
    return Game.model_validate(data)


def _dump(game: Game) -> GameRecord:
    return cast(GameRecord, game.model_dump())


def _determine_winner(p1: Choice, p2: Choice) -> Winner:
    if p1 == p2:
        return "draw"
    return "player1" if p2 in _BEATS[p1] else "player2"


def create_game() -> Game:
    game = Game(
        id=secrets.token_hex(8),
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    games = _load_games()
    games[game.id] = _dump(game)
    _save_games(games)
    return game


def make_move(game_id: str, player: int, choice: str) -> Game:
    if player not in (1, 2):
        raise ValueError("Player must be 1 or 2")
    if choice not in _VALID_CHOICES:
        raise ValueError(f"Choice must be one of: {', '.join(sorted(_VALID_CHOICES))}")

    games = _load_games()
    if game_id not in games:
        raise KeyError(f"Game {game_id!r} not found")

    game = _hydrate(games[game_id])

    if game.status == "complete":
        raise ValueError("Game is already complete")

    move: Choice = cast(Choice, choice)
    current = game.player1_move if player == 1 else game.player2_move
    if current is not None:
        raise ValueError(f"Player {player} has already made a move")

    if player == 1:
        game.player1_move = move
    else:
        game.player2_move = move

    if game.player1_move is not None and game.player2_move is not None:
        game.winner = _determine_winner(game.player1_move, game.player2_move)
        game.status = "complete"

    games[game_id] = _dump(game)
    _save_games(games)
    return game
