"""Shared fixtures and fakes."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from rps.api.deps import get_repository
from rps.main import create_app
from rps.models import Game
from rps.service import GameService


class FakeRepository:
    """In-memory GameRepository."""

    def __init__(self) -> None:
        self.games: dict[str, Game] = {}

    def get(self, game_id: str) -> Game | None:
        game = self.games.get(game_id)
        return game.model_copy() if game else None

    def save(self, game: Game) -> None:
        self.games[game.id] = game.model_copy()


@pytest.fixture
def repo() -> FakeRepository:
    return FakeRepository()


@pytest.fixture
def service(repo: FakeRepository) -> GameService:
    return GameService(repo)


@pytest.fixture
def api_client(repo: FakeRepository) -> Iterator[TestClient]:
    app = create_app()
    app.dependency_overrides[get_repository] = lambda: repo
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
