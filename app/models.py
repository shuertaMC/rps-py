from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

Choice = Literal["rock", "paper", "scissors"]
Status = Literal["waiting", "complete"]
Winner = Literal["player1", "player2", "draw"]


class Game(BaseModel):
    id: str
    player1_move: Choice | None = None
    player2_move: Choice | None = None
    status: Status = "waiting"
    winner: Winner | None = None
    created_at: str


class MakeMoveRequest(BaseModel):
    player: int
    choice: str
