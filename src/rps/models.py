"""Pydantic models for games and requests."""

from __future__ import annotations

from pydantic import BaseModel

from rps.enums import Choice, Status, Winner


class Game(BaseModel):
    id: str
    player1_move: Choice | None = None
    player2_move: Choice | None = None
    status: Status = Status.WAITING
    winner: Winner | None = None
    created_at: str


class MakeMoveRequest(BaseModel):
    player: int
    choice: str
