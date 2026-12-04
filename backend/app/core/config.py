from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError
from starlette.requests import HTTPConnection


def parse_database_url(value: str) -> URL:
    try:
        url = make_url(value)
    except (ArgumentError, ValueError):
        raise ValueError("Expected a postgresql+psycopg database URL") from None
    if url.drivername != "postgresql+psycopg" or not url.database:
        raise ValueError("Expected a postgresql+psycopg URL with a database name")
    return url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[3] / ".env",
        extra="ignore",
        hide_input_in_errors=True,
        env_ignore_empty=True,
    )

    database_url: SecretStr
    test_database_url: SecretStr | None = None
    jwt_secret: SecretStr | None = None
    jwt_access_minutes: int = Field(default=30, ge=1, le=1440)
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]
    demo_mode: bool = False
    openai_api_key: SecretStr | None = None
    openai_chat_model: str | None = None
    openai_transcription_model: str | None = None
    openai_embedding_model: str = "text-embedding-3-small"
    embedding_dimension: int = Field(default=1536, gt=0)
    audio_retention_enabled: bool = False
    resource_storage_path: Path = Path(__file__).resolve().parents[3] / ".classsync-storage"
    analytics_threshold: int = Field(default=2, ge=2)
    analytics_min_group_size: int | None = Field(default=None, ge=2)

    @property
    def group_size(self) -> int:
        if self.analytics_min_group_size is not None:
            return self.analytics_min_group_size
        return 2 if self.demo_mode else 3

    @field_validator("database_url", "test_database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None:
            parse_database_url(value.get_secret_value())
        return value

    @field_validator("jwt_secret")
    @classmethod
    def validate_jwt_secret(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and len(value.get_secret_value().encode()) < 32:
            raise ValueError("JWT_SECRET must have at least 32 bytes")
        return value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_origins(cls, value: str | list[str]) -> list[str]:
        origins = (
            [item.strip() for item in value.split(",") if item.strip()]
            if isinstance(value, str)
            else value
        )
        for origin in origins:
            parts = urlsplit(origin)
            if (
                parts.scheme not in {"http", "https"}
                or not parts.hostname
                or parts.username is not None
                or "*" in origin
                or parts.path
                or parts.query
                or parts.fragment
            ):
                raise ValueError("CORS_ORIGINS must contain exact HTTP(S) origins")
        return origins


def get_settings(connection: HTTPConnection) -> Settings:
    return connection.app.state.settings
