"""HTTP routes."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from rps.api.deps import get_service
from rps.models import Game, MakeMoveRequest
from rps.service import GameService

router = APIRouter()

ServiceDep = Annotated[GameService, Depends(get_service)]


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/games", status_code=201)
async def create_game(service: ServiceDep) -> Game:
    return service.create_game()


@router.post("/games/{game_id}/moves")
async def make_move(game_id: str, body: MakeMoveRequest, service: ServiceDep) -> Game:
    return service.make_move(game_id, body.player, body.choice)
