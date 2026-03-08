from __future__ import annotations

from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    project_name: str = "DSPM API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./dspm.db"
    secret_key: str = "CHANGE_ME"
    access_token_expire_minutes: int = 60 * 24
    jwt_algorithm: str = "HS256"
    cors_origins: List[str] = ["*"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> List[str]:
        if isinstance(value, str):
            items = [item.strip() for item in value.split(",") if item.strip()]
            return items or ["*"]
        if isinstance(value, list):
            return value
        return ["*"]

    def cors_origins_list(self) -> List[str]:
        return self.cors_origins


settings = Settings()
