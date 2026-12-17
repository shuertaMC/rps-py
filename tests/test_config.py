from __future__ import annotations

from pathlib import Path

import pytest

from rps.api.deps import get_repository, get_settings
from rps.config import DEFAULT_DATA_PATH, PROJECT_ROOT, Settings
from rps.repository import JsonGameRepository


def test_default_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RPS_DATA_PATH", raising=False)
    settings = Settings(_env_file=None)
    assert settings.data_path == DEFAULT_DATA_PATH
    assert DEFAULT_DATA_PATH == PROJECT_ROOT / "var" / "data" / "games.json"


def test_env_override(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("RPS_DATA_PATH", str(tmp_path / "g.json"))
    assert Settings(_env_file=None).data_path == tmp_path / "g.json"


def test_dotenv_file(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("RPS_DATA_PATH", raising=False)
    env = tmp_path / ".env"
    env.write_text(f"RPS_DATA_PATH={tmp_path / 'from_env.json'}\nOTHER=1\n")
    assert Settings(_env_file=env).data_path == tmp_path / "from_env.json"


def test_get_settings_cached_and_repository(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("RPS_DATA_PATH", str(tmp_path / "x.json"))
    get_settings.cache_clear()
    try:
        settings = get_settings()
        assert get_settings() is settings
        assert isinstance(get_repository(settings), JsonGameRepository)
    finally:
        get_settings.cache_clear()
