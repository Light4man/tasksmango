from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from trackerbot.enums import Locale
from trackerbot.utils.timezones import validate_timezone


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    bot_token: str = Field(alias="BOT_TOKEN")
    database_url: str = Field(alias="DATABASE_URL")
    redis_url: str = Field(alias="REDIS_URL")
    default_locale: Locale = Field(default=Locale.RU, alias="DEFAULT_LOCALE")
    default_timezone: str = Field(default="Europe/Kiev", alias="DEFAULT_TIMEZONE")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    @field_validator("default_timezone")
    @classmethod
    def validate_default_timezone(cls, value: str) -> str:
        return validate_timezone(value)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
