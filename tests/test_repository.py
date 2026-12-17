from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from rps.enums import Choice, Status, Winner
from rps.models import Game
from rps.repository import JsonGameRepository


def _game(game_id: str = "abc") -> Game:
    return Game(id=game_id, created_at="2024-01-01T00:00:00+00:00")


def test_missing_file(tmp_path: Path) -> None:
    repo = JsonGameRepository(tmp_path / "games.json")
    assert repo.get("abc") is None


def test_round_trip(tmp_path: Path) -> None:
    repo = JsonGameRepository(tmp_path / "nested" / "games.json")
    game = _game()
    game.player1_move = Choice.ROCK
    game.player2_move = Choice.PAPER
    game.status = Status.COMPLETE
    game.winner = Winner.PLAYER2
    repo.save(game)
    repo.save(_game("other"))
    assert repo.get("abc") == game
    assert repo.get("other") == _game("other")
    assert repo.get("nope") is None


def test_json_format(tmp_path: Path) -> None:
    path = tmp_path / "games.json"
    JsonGameRepository(path).save(_game())
    expected = {
        "abc": {
            "id": "abc",
            "player1_move": None,
            "player2_move": None,
            "status": "waiting",
            "winner": None,
            "created_at": "2024-01-01T00:00:00+00:00",
        }
    }
    assert path.read_text() == json.dumps(expected, indent=4)


def test_loads_existing_file(tmp_path: Path) -> None:
    path = tmp_path / "games.json"
    path.write_text(
        json.dumps(
            {
                "x": {
                    "id": "x",
                    "player1_move": "rock",
                    "player2_move": None,
                    "status": "waiting",
                    "winner": None,
                    "created_at": "t",
                }
            },
            indent=4,
        )
    )
    game = JsonGameRepository(path).get("x")
    assert game is not None
    assert game.player1_move == Choice.ROCK


def test_no_leftover_temp_files(tmp_path: Path) -> None:
    repo = JsonGameRepository(tmp_path / "games.json")
    repo.save(_game("a"))
    repo.save(_game("b"))
    assert [p.name for p in tmp_path.iterdir()] == ["games.json"]


def test_atomic_write_failure_keeps_original(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "games.json"
    repo = JsonGameRepository(path)
    repo.save(_game("a"))
    before = path.read_text()

    def boom(src: object, dst: object) -> None:
        raise OSError("replace failed")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError, match="replace failed"):
        repo.save(_game("b"))
    assert path.read_text() == before
    assert [p.name for p in tmp_path.iterdir()] == ["games.json"]


def test_uses_os_replace_in_same_directory(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    path = tmp_path / "games.json"
    calls: list[tuple[Path, Path]] = []
    real_replace = os.replace

    def spy(src: str, dst: Path) -> None:
        calls.append((Path(src), Path(dst)))
        real_replace(src, dst)

    monkeypatch.setattr(os, "replace", spy)
    JsonGameRepository(path).save(_game())
    assert len(calls) == 1
    assert calls[0][0].parent == tmp_path
    assert calls[0][1] == path
