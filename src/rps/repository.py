"""Game persistence: a Protocol and an atomic-write JSON file implementation."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Protocol

from rps.models import Game


class GameRepository(Protocol):
    def get(self, game_id: str) -> Game | None: ...

    def save(self, game: Game) -> None: ...


class JsonGameRepository:
    """Stores all games in one JSON file keyed by game id (4-space indent)."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def _load(self) -> dict[str, Game]:
        if not self._path.exists():
            return {}
        with self._path.open() as f:
            raw: dict[str, object] = json.load(f)
        return {key: Game.model_validate(value) for key, value in raw.items()}

    def _write(self, games: dict[str, Game]) -> None:
        payload = {key: game.model_dump(mode="json") for key, game in games.items()}
        directory = self._path.parent
        directory.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(
            dir=directory, prefix=f".{self._path.name}.", suffix=".tmp"
        )
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(payload, f, indent=4)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_name, self._path)
        except BaseException:
            Path(tmp_name).unlink(missing_ok=True)
            raise

    def get(self, game_id: str) -> Game | None:
        return self._load().get(game_id)

    def save(self, game: Game) -> None:
        games = self._load()
        games[game.id] = game
        self._write(games)
