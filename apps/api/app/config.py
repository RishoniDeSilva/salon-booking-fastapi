from datetime import time
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Reads each field from an environment variable of the same name (case does not matter), then .env."""

    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "postgresql+psycopg://salon:salon@localhost:5433/salon"

    salon_timezone: str = "Asia/Colombo"
    opening_time: time = time(9, 0)
    closing_time: time = time(18, 0)
    closed_weekdays: list[int] = [6]  # Monday is 0, Sunday is 6
    slot_minutes: int = 15


@lru_cache
def get_settings() -> Settings:
    return Settings()
