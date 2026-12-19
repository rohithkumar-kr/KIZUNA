"""Tests for centralized typed configuration loading (M1)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import AppSettings, clear_settings_cache, get_settings


def test_default_settings_safe_and_valid(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("KIZUNA_ENVIRONMENT", raising=False)
    monkeypatch.delenv("KIZUNA_DATABASE_URL", raising=False)
    monkeypatch.delenv("KIZUNA_REDIS_URL", raising=False)
    monkeypatch.delenv("KIZUNA_MINIO_ENDPOINT", raising=False)

    settings = AppSettings(_env_file=None)  # type: ignore[call-arg]
    assert settings.environment == "development"
    assert settings.api_v1_prefix == "/api/v1"
    assert settings.port == 8000
    assert settings.database_url is None
    assert settings.redis_url is None
    assert settings.minio_endpoint is None
    assert settings.cors_origins == ["http://localhost:3000"]


def test_cors_origins_comma_separated_parsing() -> None:
    settings = AppSettings(
        _env_file=None,  # type: ignore[call-arg]
        cors_origins="http://localhost:3000, https://kizuna.example.com ",  # type: ignore[arg-type]
    )
    assert settings.cors_origins == ["http://localhost:3000", "https://kizuna.example.com"]


def test_api_prefix_must_start_with_slash() -> None:
    with pytest.raises(ValidationError, match="must start with '/'"):
        AppSettings(_env_file=None, api_v1_prefix="api/v1")  # type: ignore[call-arg]


def test_invalid_port_rejected() -> None:
    with pytest.raises(ValidationError):
        AppSettings(_env_file=None, port=99999)  # type: ignore[call-arg]


def test_invalid_log_level_rejected() -> None:
    with pytest.raises(ValidationError):
        AppSettings(_env_file=None, log_level="VERBOSE")  # type: ignore[call-arg, arg-type]


def test_production_wildcard_cors_with_credentials_rejected() -> None:
    with pytest.raises(ValidationError, match="Wildcard CORS"):
        AppSettings(
            _env_file=None,  # type: ignore[call-arg]
            environment="production",
            cors_origins=["*"],
            cors_allow_credentials=True,
        )


def test_secret_fields_masked_and_effective_celery_fallback() -> None:
    settings = AppSettings(
        _env_file=None,  # type: ignore[call-arg]
        database_url="postgresql+asyncpg://user:super-secret@localhost:5432/kizuna",  # type: ignore[arg-type]
        redis_url="redis://:redis-pass@localhost:6379/0",  # type: ignore[arg-type]
    )
    rendered = repr(settings)
    assert "super-secret" not in rendered
    assert "redis-pass" not in rendered
    assert settings.effective_celery_broker_url() == "redis://:redis-pass@localhost:6379/0"
    assert settings.effective_celery_result_backend() == "redis://:redis-pass@localhost:6379/0"


def test_settings_cache_reset(monkeypatch: pytest.MonkeyPatch) -> None:
    clear_settings_cache()
    monkeypatch.setenv("KIZUNA_APP_NAME", "KIZUNA Test One")
    assert get_settings().app_name == "KIZUNA Test One"

    clear_settings_cache()
    monkeypatch.setenv("KIZUNA_APP_NAME", "KIZUNA Test Two")
    assert get_settings().app_name == "KIZUNA Test Two"
    clear_settings_cache()
