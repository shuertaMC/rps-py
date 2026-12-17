import json
import secrets
from datetime import UTC, datetime
from pathlib import Path
from typing import cast

from .models import Game, GameRecord, Move, Status, Winner

_BEATS: dict[Move, Move] = {
    Move.ROCK: Move.SCISSORS,
    Move.SCISSORS: Move.PAPER,
    Move.PAPER: Move.ROCK,
}


def _load_games(path: Path) -> dict[str, GameRecord]:
    if not path.exists():
        return {}
    return cast(dict[str, GameRecord], json.loads(path.read_text()))


def _save_games(path: Path, games: dict[str, GameRecord]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(games, indent=4))


def _to_record(game: Game) -> GameRecord:
    return cast(GameRecord, game.model_dump(mode="json"))


def _determine_winner(p1: Move, p2: Move) -> Winner:
    if p1 == p2:
        return Winner.DRAW
    return Winner.PLAYER1 if _BEATS[p1] == p2 else Winner.PLAYER2


def create_game(path: Path) -> Game:
    game = Game(
        id=secrets.token_hex(8),
        created_at=datetime.now(UTC).isoformat(),
    )
    games = _load_games(path)
    games[game.id] = _to_record(game)
    _save_games(path, games)
    return game


def make_move(path: Path, game_id: str, player: int, choice: Move) -> Game:
    if player not in (1, 2):
        raise ValueError("Player must be 1 or 2")

    games = _load_games(path)
    if game_id not in games:
        raise KeyError(f"Game {game_id!r} not found")

    game = Game(**games[game_id])

    if game.status == Status.COMPLETE:
        raise ValueError("Game is already complete")

    match player:
        case 1:
            if game.player1_move is not None:
                raise ValueError("Player 1 has already made a move")
            game.player1_move = choice
        case 2:
            if game.player2_move is not None:
                raise ValueError("Player 2 has already made a move")
            game.player2_move = choice
        case _:
            raise ValueError("Player must be 1 or 2")

    if game.player1_move is not None and game.player2_move is not None:
        game.winner = _determine_winner(game.player1_move, game.player2_move)
        game.status = Status.COMPLETE

    games[game_id] = _to_record(game)
    _save_games(path, games)
    return game
