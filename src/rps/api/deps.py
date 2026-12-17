"""Dependency providers for the HTTP layer."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from fastapi import Depends

from rps.config import Settings
from rps.repository import GameRepository, JsonGameRepository
from rps.service import GameService


@lru_cache
def get_settings() -> Settings:
    return Settings()


def get_repository(
    settings: Annotated[Settings, Depends(get_settings)],
) -> GameRepository:
    return JsonGameRepository(settings.data_path)


def get_service(
    repository: Annotated[GameRepository, Depends(get_repository)],
) -> GameService:
    return GameService(repository)
