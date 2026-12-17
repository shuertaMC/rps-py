from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT = Path(__file__).parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    storage_path: Path = _ROOT / "var" / "data" / "games.json"


@lru_cache
def get_settings() -> Settings:
    return Settings()
