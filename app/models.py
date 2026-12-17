from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

Choice = Literal["rock", "paper", "scissors"]
Winner = Literal["player1", "player2", "draw"]
Status = Literal["waiting", "complete"]
Player = Literal[1, 2]


class Game(BaseModel):
    id: str
    player1_move: Choice | None = None
    player2_move: Choice | None = None
    status: Status = "waiting"
    winner: Winner | None = None
    created_at: str


class MakeMoveRequest(BaseModel):
    # Kept loose at the boundary; narrowed in the service after runtime validation
    # so that the existing error responses are unchanged.
    player: int
    choice: str
