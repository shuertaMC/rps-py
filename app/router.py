from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from . import service
from .models import Game, MakeMoveRequest
from .settings import Settings, get_settings

router = APIRouter()

SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.post("/games", status_code=201)
async def create_game(settings: SettingsDep) -> Game:
    return service.create_game(settings.storage_path)


@router.post("/games/{game_id}/moves")
async def make_move(game_id: str, body: MakeMoveRequest, settings: SettingsDep) -> Game:
    try:
        return service.make_move(settings.storage_path, game_id, body.player, body.choice)
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found") from None
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from None
    except Exception:
        raise HTTPException(status_code=500, detail="An unexpected error occurred") from None
