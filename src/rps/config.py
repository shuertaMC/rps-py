"""Application settings (environment variables and ``.env`` support)."""

from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_PATH = PROJECT_ROOT / "var" / "data" / "games.json"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="RPS_", env_file=".env", extra="ignore"
    )

    data_path: Path = DEFAULT_DATA_PATH
