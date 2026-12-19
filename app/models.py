from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

Move = Literal["rock", "paper", "scissors"]
Winner = Literal["player1", "player2", "draw"]
Status = Literal["waiting", "complete"]


class Game(BaseModel):
    id: str
    player1_move: Move | None = None
    player2_move: Move | None = None
    status: Status = "waiting"
    winner: Winner | None = None
    created_at: str


class MakeMoveRequest(BaseModel):
    player: int
    choice: str
