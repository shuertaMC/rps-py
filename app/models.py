from enum import StrEnum
from typing import Literal, TypedDict

from pydantic import BaseModel


class Move(StrEnum):
    ROCK = "rock"
    PAPER = "paper"
    SCISSORS = "scissors"


class Status(StrEnum):
    WAITING = "waiting"
    COMPLETE = "complete"


class Winner(StrEnum):
    PLAYER1 = "player1"
    PLAYER2 = "player2"
    DRAW = "draw"


class GameRecord(TypedDict):
    """Shape of a game as persisted in the JSON storage file."""

    id: str
    player1_move: str | None
    player2_move: str | None
    status: str
    winner: str | None
    created_at: str


class Game(BaseModel):
    id: str
    player1_move: Move | None = None
    player2_move: Move | None = None
    status: Status = Status.WAITING
    winner: Winner | None = None
    created_at: str


class MakeMoveRequest(BaseModel):
    player: Literal[1, 2]
    choice: Move
