"""Centralized, typed environment configuration loader (M1)."""

from __future__ import annotations

from functools import lru_cache
from typing import Annotated

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from app.core.interfaces import Environment, LogLevel


class AppSettings(BaseSettings):
    """Validated runtime settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="KIZUNA_",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="KIZUNA API", min_length=1)
    app_version: str = Field(default="0.1.0-m1", min_length=1)
    environment: Environment = "development"
    api_v1_prefix: str = "/api/v1"
    log_level: LogLevel = "INFO"
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)

    # CORS origins (comma-separated string or JSON list via env)
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default_factory=lambda: ["http://localhost:3000"]
    )
    cors_allow_credentials: bool = True

    # Optional dependency endpoints (empty => honestly reported as not_configured)
    database_url: SecretStr | None = None
    redis_url: SecretStr | None = None
    celery_broker_url: SecretStr | None = None
    celery_result_backend: SecretStr | None = None
    minio_endpoint: str | None = None
    readiness_timeout_seconds: float = Field(default=2.0, gt=0.0, le=30.0)

    # Observability
    otel_service_name: str = "kizuna-backend"
    otel_enabled: bool = True

    @field_validator("api_v1_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        cleaned = value.strip().rstrip("/")
        if not cleaned.startswith("/"):
            raise ValueError("api_v1_prefix must start with '/'")
        return cleaned

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> list[str]:
        if value is None or value == "":
            return []
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        if isinstance(value, list):
            return [str(item).strip() for item in value if str(item).strip()]
        raise ValueError("cors_origins must be a comma-separated string or list of URLs")

    @field_validator(
        "database_url",
        "redis_url",
        "celery_broker_url",
        "celery_result_backend",
        mode="before",
    )
    @classmethod
    def empty_secret_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("minio_endpoint", mode="before")
    @classmethod
    def empty_str_to_none(cls, value: object) -> str | None:
        if value is None:
            return None
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None
        raise ValueError("minio_endpoint must be a string URL")

    @model_validator(mode="after")
    def validate_production_safety(self) -> AppSettings:
        if (
            self.environment == "production"
            and self.cors_allow_credentials
            and "*" in self.cors_origins
        ):
            raise ValueError(
                "Wildcard CORS origin '*' is forbidden when credentials are allowed in production."
            )
        return self

    def effective_celery_broker_url(self) -> str | None:
        if self.celery_broker_url is not None:
            return self.celery_broker_url.get_secret_value()
        if self.redis_url is not None:
            return self.redis_url.get_secret_value()
        return None

    def effective_celery_result_backend(self) -> str | None:
        if self.celery_result_backend is not None:
            return self.celery_result_backend.get_secret_value()
        if self.redis_url is not None:
            return self.redis_url.get_secret_value()
        return None


@lru_cache(maxsize=1)
def get_settings() -> AppSettings:
    """Return cached validated application settings."""
    return AppSettings()


def clear_settings_cache() -> None:
    """Clear cached settings (intended for tests)."""
    get_settings.cache_clear()
